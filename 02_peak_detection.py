"""Generate review-only candidates and full-timeline biopeaks inputs."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import neurokit2 as nk
import numpy as np
import pandas as pd

from workflow_io import CHANNELS, GOOD, approvals, load_clean, read_json, sha, version_folder, write_json

METHOD = {"ecg":"neurokit", "ppg":"elgendi"}


def candidates(frame, grid, ch, rate):
    values = frame[ch].to_numpy()
    valid = np.isfinite(values) & frame[ch+"_status"].isin(GOOD).to_numpy()
    cuts = np.flatnonzero((valid[1:] != valid[:-1]) | (np.diff(grid)!=1))+1
    peaks, warnings = [], []
    for rows in np.split(np.arange(len(frame)), cuts):
        if not valid[rows[0]]:
            continue
        x = values[rows]
        if len(x)<10*rate or np.ptp(x)==0:
            reason = "short or constant detection span"
        else:
            func, key = (nk.ecg_peaks,"ECG_R_Peaks") if ch=="ecg" else (nk.ppg_peaks,"PPG_Peaks")
            try:
                _, info = func(x,sampling_rate=rate,method=METHOD[ch],correct_artifacts=False)
                indices = np.asarray(info[key],dtype=int)
                peaks.extend(rows[indices].tolist())
                if len(indices):
                    continue
                reason = "no automatic peaks"
            except (ValueError, IndexError, ZeroDivisionError) as exc:
                reason = f"detector could not process span: {exc}"
        warnings.append(dict(channel=ch,start_s=grid[rows[0]]/rate,end_s=(grid[rows[-1]]+1)/rate,reason=reason))
    return np.asarray(peaks,dtype=int), warnings


def prepare(path):
    meta, frame, grid = load_clean(path)
    rate = meta["export_grid_hz"]
    auto = version_folder("peaks_auto",meta)
    auto.parent.mkdir(parents=True,exist_ok=True)
    if not auto.exists():
        with TemporaryDirectory(dir=auto.parent) as tmp:
            stage = Path(tmp)/"bundle"
            stage.mkdir()
            warnings = []
            for ch in CHANNELS:
                peaks, issues = candidates(frame,grid,ch,rate)
                warnings.extend(issues)
                times = frame.time_s.to_numpy()[peaks]
                table = pd.DataFrame(dict(sample_index=peaks,time_s=times))
                table = table.assign(recording_id=meta["recording_id"],channel=ch,method=METHOD[ch],
                                     export_grid_hz=rate,correct_artifacts=False)
                table.to_csv(stage/f"{ch}_detections.csv",index=False)
                pd.DataFrame({"peaks":times}).to_csv(stage/f"{ch}_peaks.csv",index=False)
                # Biopeaks Custom uses a constant grid. Two columns keep empty signal rows in the reader.
                wave = pd.Series(frame[ch].to_numpy(),index=grid).reindex(range(grid[-1]+1))
                wave.rename("signal").to_csv(stage/f"{ch}_signal.csv",index_label="grid_index")
            write_json(stage/"detection.json",dict(cleaning_sha256=sha(path),neurokit2=nk.__version__,
                       warnings=warnings,files={p.name:sha(p) for p in stage.glob("*.csv")}))
            stage.rename(auto)
    detection = read_json(auto/"detection.json")
    if detection["cleaning_sha256"]!=sha(path) or any(sha(auto/f)!=h for f,h in detection["files"].items()):
        raise ValueError("Automatic bundle changed. Restore it before review.")
    review = version_folder("peaks_reviewed",meta)
    review.mkdir(parents=True,exist_ok=True)
    log = dict(recording_id=meta["recording_id"],version=meta["version"],detection_sha256=sha(auto/"detection.json"),
               channels={ch:dict(status="unreviewed",consecutive_beats_verified=False,reviewed_sha256="",
                                 exclusions=[],notes="") for ch in CHANNELS})
    import json
    try:
        with (review/"review.json").open("x",encoding="utf-8") as handle:
            json.dump(log,handle,indent=2)
    except FileExistsError:
        pass
    print(f"Biopeaks inputs: {auto} | reviewed files: {review} | export grid: {rate:g} Hz")
    return meta


def review_queue(recordings):
    """Use the installed biopeaks editor for each recording/channel in turn."""
    try:
        from biopeaks.controller import Controller
        from biopeaks.model import Model
        from biopeaks.view import View
        from PySide6.QtCore import QLockFile, Qt
        from PySide6.QtWidgets import QApplication, QMessageBox
    except ImportError as exc:
        raise SystemExit(f"Biopeaks could not start ({exc}). Use the project Python or "
                         "--detect-only and open the exported files in standalone biopeaks.") from exc

    class PeakModel(Model):
        @Model.peaks.setter
        def peaks(self, value):
            # biopeaks 1.4.4 displays zero/one peak but otherwise retains the old array.
            if isinstance(value, np.ndarray) and value.size <= 1:
                self._peaks = value
            Model.peaks.fset(self, value)

    class PeakController(Controller):
        def edit_peaks(self, event):
            if event.xdata is None or event.key not in ("a", "d"):
                return
            if event.key == "d" and not self._model.peaks.size:
                return
            super().edit_peaks(event)

    class QueueView(View):
        advance = False

        def closeEvent(self, event):
            if self.isWindowModified() and QMessageBox.question(
                    self, "Unsaved edits", "Discard unsaved peak edits and close?",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                event.ignore()
                return
            super().closeEvent(event)

    app = QApplication([])
    from contextlib import ExitStack
    total = len(recordings)
    for number, meta in enumerate(recordings, 1):
        auto = version_folder("peaks_auto", meta)
        review = version_folder("peaks_reviewed", meta)
        models = {}
        previous_hash = {}
        with ExitStack() as locks:
            for ch in CHANNELS:
                destination = review / f"{ch}_reviewed.csv"
                lock = QLockFile(str(destination) + ".lock")
                if not lock.tryLock(0):
                    raise SystemExit(f"Close the other review window for {destination} and run again.")
                locks.callback(lock.unlock)
                model = PeakModel()
                model.sfreq = meta["export_grid_hz"]
                values = pd.read_csv(auto / f"{ch}_signal.csv").signal.to_numpy()
                model.sec = np.arange(len(values)) / model.sfreq
                model.signal = values
                model.loaded = True
                model.set_peakseditable(2)
                source = destination if destination.exists() else auto / f"{ch}_peaks.csv"
                previous_hash[ch] = sha(destination) if destination.exists() else None
                table = pd.read_csv(source)
                if list(table.columns) != ["peaks"]:
                    raise ValueError(f"Expected a peaks column: {source}")
                ticks = table.peaks.to_numpy(dtype=float) * model.sfreq
                peaks = np.rint(ticks).astype(int)
                if (not np.allclose(ticks, peaks, rtol=0, atol=1e-5) or (np.diff(peaks)<=0).any()
                        or (peaks<0).any() or (peaks>=len(values)).any() or not np.isfinite(values[peaks]).all()):
                    raise ValueError(f"Invalid reviewed peak positions: {source}")
                model.peaks = peaks
                models[ch] = model
            ecg, ppg = models["ecg"], models["ppg"]
            if len(ecg.signal) != len(ppg.signal):
                raise ValueError("The paired waveforms must share an export grid.")
            view = QueueView(ecg, PeakController(ecg))
            view.plot_signal(ecg.signal)
            view.plot_peaks(ecg.peaks)
            view.editcheckbox.setChecked(True)
            view.optionsgroup.hide()
            view.canvas2.hide()
            view.ax10.plot(ppg.sec, ppg.signal, color="#177568", linewidth=1)
            dots, = view.ax10.plot(ppg.sec[ppg.peaks], ppg.signal[ppg.peaks], "o", color="darkorange")
            view.ax00.set_ylabel("ECG (mV)")
            view.ax10.set_ylabel("PPG (V)")
            view.ax10.get_xaxis().set_visible(True)
            view.ax10.set_xlabel("Elapsed seconds")
            view.canvas1.setFocusPolicy(Qt.ClickFocus)
            ppg_controller = PeakController(ppg)
            view.canvas1.mpl_connect("key_press_event", ppg_controller.edit_peaks)
            def update_ppg(peaks):
                dots.set_data(ppg.sec[peaks], ppg.signal[peaks])
                view.setWindowModified(True)
                view.canvas1.draw_idle()
            ppg.peaks_changed.connect(update_ppg)
            view.canvas0.mpl_connect("draw_event", lambda _: view.canvas1.draw_idle())
            for item in view.menuBar().actions():
                item.setVisible(False)
            view.setWindowTitle(f"biopeaks | {number}/{total} | {meta['recording_id']} | ECG + PPG[*]")
            ecg.peaks_changed.connect(lambda _: view.setWindowModified(True))

            def save(advance=False):
                try:
                    for ch in CHANNELS:
                        destination = review / f"{ch}_reviewed.csv"
                        current_hash = sha(destination) if destination.exists() else None
                        if current_hash != previous_hash[ch]:
                            raise ValueError(f"{destination.name} changed externally. Reopen before saving.")
                    with TemporaryDirectory(dir=review) as tmp:
                        for ch, model in models.items():
                            pd.DataFrame({"peaks":model.peaks/model.sfreq}).to_csv(Path(tmp)/f"{ch}_reviewed.csv",index=False)
                        for ch in CHANNELS:
                            destination = review / f"{ch}_reviewed.csv"
                            (Path(tmp)/destination.name).replace(destination)
                            previous_hash[ch] = sha(destination)
                except (OSError, ValueError) as exc:
                    QMessageBox.warning(view, "Save failed", str(exc))
                    return
                view.setWindowModified(False)
                ecg.status = "Saved ECG and PPG peak lists"
                if advance:
                    view.advance = True
                    view.close()

            page = 0
            duration = len(ecg.signal)/ecg.sfreq
            # Ten-second pages cover only the 0–180 s experimental protocol.
            last_page = max(0, int(np.ceil(min(180.0, duration) / 10)) - 1)
            back = view.menuBar().addAction("Previous 10 s")
            forward = view.menuBar().addAction("Next 10 s")
            back.setShortcut("Left")
            forward.setShortcut("Right")
            def show_page(index):
                nonlocal page
                page = max(0, min(index, last_page))
                start, end = page*10, min(page*10+10, duration)
                # Explicitly synchronize the ECG (top) and PPG (bottom) axes.
                view.ax00.set_xlim(start,end)
                view.ax10.set_xlim(start,end)
                lo, hi = ecg.sec.searchsorted([start,end])
                for axis, model in ((view.ax00,ecg),(view.ax10,ppg)):
                    segment = model.signal[lo:hi]
                    finite = segment[np.isfinite(segment)]
                    if len(finite):
                        low, high = finite.min(), finite.max()
                        pad = (high-low)*.08 or max(abs(low)*.01,1e-6)
                        axis.set_ylim(low-pad,high+pad)
                back.setEnabled(page>0)
                forward.setEnabled(page<last_page)
                ecg.status = f"{start:g}–{end:g} s | Click ECG or PPG to edit peaks (A/D)"
                view.canvas0.draw_idle()
                view.canvas1.draw_idle()
            back.triggered.connect(lambda: show_page(page-1))
            forward.triggered.connect(lambda: show_page(page+1))
            show_page(0)
            view.menuBar().addAction("Save").triggered.connect(lambda: save())
            view.menuBar().addAction("Save and next" if number < total else "Save and finish"
                                     ).triggered.connect(lambda: save(True))
            def skip():
                if view.close():
                    view.advance = True
            view.menuBar().addAction("Skip").triggered.connect(skip)

            view.show()
            app.exec()
            if not view.advance:
                return
            view.deleteLater()



if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording",nargs="?",help="Recording ID; omit to process all approved recordings")
    parser.add_argument("--detect-only", action="store_true", help="Prepare files without opening biopeaks")
    args = parser.parse_args()
    paths=approvals(args.recording)
    if not paths:
        print("No paired cleaning approvals yet. Review notebook 01 first.")
    recordings = [prepare(path) for path in paths]
    if recordings and not args.detect_only:
        review_queue(recordings)
