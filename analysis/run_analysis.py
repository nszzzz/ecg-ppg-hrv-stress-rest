"""Reproducible, conservative ECG/PPG interval analysis."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
INPUT = BASE / 'input' / 'analysis_ready'
OUTPUT = BASE / 'results'
OUTPUT.mkdir(exist_ok=True)
PHASES = {'REST':(0,60),'STRESS':(60,120),'RECOVERY':(120,180)}
MIN_COVERAGE = 45.0  # pragmatic QC screen, not validated physiological cutoff
MAX_HR_DISCREPANCY = 20.0  # screening flag only, not a medical cutoff

def load():
    all_usable=[]; all_audit=[]; qualities=[]
    for folder in sorted(INPUT.glob('recording_*')):
        revisions=list(folder.glob('*/*/approved_intervals.csv'))
        if len(revisions)!=1:
            raise ValueError(f'Expected one revision for {folder.name}, found {len(revisions)}; choose explicitly before analysis.')
        p=revisions[0]; a=p.with_name('interval_audit.csv'); q=p.with_name('quality.json')
        if not a.exists() or not q.exists(): raise FileNotFoundError(f'Missing audit/quality for {p}')
        approved=pd.read_csv(p); audit=pd.read_csv(a); qual=json.loads(q.read_text())
        for df in (approved,audit):
            if not (df['recording_id']==folder.name).all(): raise ValueError('Recording identifier mismatch')
            if 'usable' not in df: raise ValueError('Missing usable column')
        if not approved['usable'].astype(bool).all(): raise ValueError('Approved subset includes unusable interval')
        columns=['recording_id','channel','start_index','end_index','start_s','end_s','duration_ms','phase']
        source=audit[audit.usable==True][columns].sort_values(columns).reset_index(drop=True)
        subset=approved[columns].sort_values(columns).reset_index(drop=True)
        if not source.equals(subset):raise ValueError(f'Approved not identical to audited usable subset: {folder.name}')
        if not np.allclose((approved.end_s-approved.start_s)*1000, approved.duration_ms,rtol=0,atol=.01):raise ValueError('Bad duration')
        qualities.append({'recording_id':folder.name,'QC_type':qual.get('interval_validation'),'ecg_report':qual.get('channels',{}).get('ecg',{}).get('status'), 'ppg_report':qual.get('channels',{}).get('ppg',{}).get('status')})
        all_usable.append(approved);all_audit.append(audit)
    if not all_usable: raise FileNotFoundError(f'No input data under {INPUT}')
    return pd.concat(all_usable,ignore_index=True),pd.concat(all_audit,ignore_index=True),pd.DataFrame(qualities)

def summary(d):
    records=[]
    for (rid,channel,phase),g in d.groupby(['recording_id','channel','phase']):
        if phase not in PHASES:continue
        g=g.sort_values(['start_s','end_s']).reset_index(drop=True)
        durations=g.duration_ms.to_numpy(dtype=float)
        good=np.isfinite(durations)&(durations>0)
        g=g.loc[good].reset_index(drop=True);durations=durations[good]
        if not len(g):continue
        # Consecutive ORIGINAL peaks only. A removed beat/interval must never bridge RMSSD.
        consecutive=(g.start_index.to_numpy()[1:]==g.end_index.to_numpy()[:-1]) & (np.abs(g.start_s.to_numpy()[1:]-g.end_s.to_numpy()[:-1])<.002)
        diffs=np.diff(durations)[consecutive]
        coverage=float(durations.sum()/1000.) # used time, never extend across discarded intervals
        start,end=PHASES[phase]
        records.append(dict(recording_id=rid,channel=channel,phase=phase,intervals=len(durations),
                            coverage_s=coverage,coverage_fraction=coverage/(end-start),
                            mean_rate_bpm=float(60000/durations.mean()),
                            sdnn_ms=float(np.std(durations,ddof=1)) if len(durations)>1 else np.nan,
                            rmssd_ms=float(np.sqrt(np.mean(diffs**2))) if len(diffs) else np.nan,
                            rmssd_pairs=int(len(diffs)),
                            has_sufficient_coverage=coverage>=MIN_COVERAGE))
    return pd.DataFrame(records)

def main():
    d,a,q=load()
    print('Loaded',d.recording_id.nunique(),'recordings,',len(d),'accepted intervals,',len(a),'audited rows')
    a.assign(reason=a.exclusion_reason.fillna('accepted')).groupby(['recording_id','channel','reason']).size().rename('count').reset_index().to_csv(OUTPUT/'audit_reason_counts.csv',index=False)
    q.to_csv(OUTPUT/'quality_sources.csv',index=False)
    stats=summary(d)
    keys=['recording_id','phase'];e=stats[stats.channel=='ecg'].set_index(keys);p=stats[stats.channel=='ppg'].set_index(keys)
    paired=e[['mean_rate_bpm','sdnn_ms','rmssd_ms','coverage_s','intervals']].join(
        p[['mean_rate_bpm','sdnn_ms','rmssd_ms','coverage_s','intervals']],lsuffix='_ecg',rsuffix='_ppg',how='outer').reset_index()
    paired['mean_rate_difference_bpm']=paired.mean_rate_bpm_ppg-paired.mean_rate_bpm_ecg
    paired['sdnn_difference_ms']=paired.sdnn_ms_ppg-paired.sdnn_ms_ecg
    paired['rmssd_difference_ms']=paired.rmssd_ms_ppg-paired.rmssd_ms_ecg
    paired['screen_flag']=np.where(paired.coverage_s_ppg.isna(),'PPG_MISSING',np.where(paired.coverage_s_ppg<MIN_COVERAGE,'PPG_LOW_COVERAGE',np.where(abs(paired.mean_rate_difference_bpm)>MAX_HR_DISCREPANCY,'PPG_RATE_MISMATCH','NONE')))
    
    # Further QC screens reveal differences that should be manually inspected.
    mask=(paired.screen_flag=='NONE') & (abs(paired.rmssd_difference_ms)>50)
    paired.loc[mask,'screen_flag']='PPG_RMSSD_DIVERGENCE_REVIEW'
    mask=(paired.screen_flag=='NONE') & (abs(paired.coverage_s_ppg-paired.coverage_s_ecg)>8)
    paired.loc[mask,'screen_flag']='ECG_PPG_COVERAGE_MISMATCH_REVIEW'
    
    # Recording 04 PPG has anomalous peak count and incomplete capture; all its PPG phases need re-review.
    paired.loc[paired.recording_id=='recording_04','screen_flag']='REVIEW_RECORDING_04_PPG'
    paired['eligible_for_provisional_method_comparison']=(paired.screen_flag=='NONE')&(paired.coverage_s_ecg>=MIN_COVERAGE)
    stats=stats.merge(paired[['recording_id','phase','screen_flag','eligible_for_provisional_method_comparison']],on=keys,how='left')
    stats.to_csv(OUTPUT/'phase_metrics_all.csv',index=False,float_format='%.5f')
    paired.to_csv(OUTPUT/'method_comparison_qc.csv',index=False,float_format='%.5f')
    valid=paired[paired.eligible_for_provisional_method_comparison].copy()
    valid.to_csv(OUTPUT/'method_comparison_provisional.csv',index=False,float_format='%.5f')
    
    # Phase comparison: paired within recording, not one row per beat.
    comparisons=[]
    for channel in ['ecg','ppg']:
        clean=stats[(stats.channel==channel)&stats.has_sufficient_coverage].copy()
        if channel=='ppg':clean=clean[clean.screen_flag=='NONE']
        for metric in ['mean_rate_bpm','sdnn_ms','rmssd_ms']:
            wide=clean.pivot(index='recording_id',columns='phase',values=metric)
            if 'REST' in wide and 'STRESS' in wide:
                delta=(wide.STRESS-wide.REST).dropna()
                comparisons.append({'channel':channel,'metric':metric,'comparison':'STRESS_minus_REST','n_recordings':len(delta),'mean_delta':delta.mean(),'median_delta':delta.median(),'positive_delta_count':int((delta>0).sum())})
            if 'STRESS' in wide and 'RECOVERY' in wide:
                delta=(wide.RECOVERY-wide.STRESS).dropna()
                comparisons.append({'channel':channel,'metric':metric,'comparison':'RECOVERY_minus_STRESS','n_recordings':len(delta),'mean_delta':delta.mean(),'median_delta':delta.median(),'positive_delta_count':int((delta>0).sum())})
    pd.DataFrame(comparisons).to_csv(OUTPUT/'phase_changes_descriptive.csv',index=False,float_format='%.5f')

    # Figure 1: ECG HR/phase with each recording as its own trajectory.
    fig,ax=plt.subplots(figsize=(8,4.7))
    for rid,g in stats[(stats.channel=='ecg')&stats.has_sufficient_coverage].groupby('recording_id'):
        g=g.set_index('phase').reindex(PHASES)
        ax.plot(list(PHASES),g.mean_rate_bpm,marker='o',label=rid)
    ax.set(title='ECG-derived mean heart rate by phase (preliminary)',ylabel='Mean heart rate (beats/min)',xlabel='Phase');ax.legend(fontsize=8);fig.tight_layout();fig.savefig(OUTPUT/'ecg_mean_heart_rate.png',dpi=180);plt.close(fig)
    
    # Figure 2: SDNN and RMSSD values, separated by sensor, with QC exclusion for PPG 04.
    fig,axes=plt.subplots(1,2,figsize=(11,4.5))
    for ax,metric in zip(axes,['sdnn_ms','rmssd_ms']):
        for channel in ['ecg','ppg']:
            sample=stats[(stats.channel==channel)&stats.has_sufficient_coverage]
            if channel=='ppg':sample=sample[sample.screen_flag=='NONE']
            med=sample.groupby('phase')[metric].median().reindex(PHASES)
            ax.plot(list(PHASES),med,marker='o',label=f'{channel.upper()} median')
        ax.set(title=metric.replace('_ms','').upper()+' (descriptive medians)',ylabel='Milliseconds',xlabel='Phase');ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(OUTPUT/'variability_phase_medians.png',dpi=180);plt.close(fig)
    
    # Figure 3: agreement visualization only for provisional comparable recordings.
    fig,axes=plt.subplots(1,2,figsize=(10,4.5))
    for ax,metric in zip(axes,['sdnn','rmssd']):
        x=valid[f'{metric}_ms_ecg'];y=valid[f'{metric}_ms_ppg'];z=(x+y)/2
        for phase in PHASES:
            sub=valid[valid.phase==phase]
            ax.scatter((sub[f'{metric}_ms_ecg']+sub[f'{metric}_ms_ppg'])/2,sub[f'{metric}_ms_ppg']-sub[f'{metric}_ms_ecg'],label=phase)
        ax.axhline(0,color='gray',linestyle='--',linewidth=1)
        ax.set(title=f'{metric.upper()} differences (exploratory)',xlabel='Mean of ECG and PPG (ms)',ylabel='PPG – ECG (ms)')
    axes[0].legend(fontsize=8);fig.tight_layout();fig.savefig(OUTPUT/'ecg_ppg_differences_exploratory.png',dpi=180);plt.close(fig)
    report=f'''# Analysis quality and interpretation notes\n\n- Dataset: {d.recording_id.nunique()} recording IDs. Confirm whether these correspond to distinct participants before inferential analysis.\n- Phases: REST [0,60), STRESS [60,120), RECOVERY [120,180) seconds.\n- Inputs: only `approved_intervals.csv` matched exactly against usable rows in `interval_audit.csv`, with matching quality JSON. This does **not** mean that manual beat review is conclusively certified.\n- Rates use `60000 / mean(interval_ms)`; SDNN uses sample standard deviation; RMSSD uses only adjacent retained intervals sharing a reviewed peak (no bridging excluded intervals).\n- Coverage threshold {MIN_COVERAGE:g}/60 s and rate discrepancy threshold {MAX_HR_DISCREPANCY:g} beats/min are exploratory quality screens, not validated medical criteria.\n- Recording 04 PPG is excluded from provisional ECG–PPG comparison pending beat re-review; its capture ends partway through STRESS and has no RECOVERY. Raw numbers remain visible in `phase_metrics_all.csv`.\n- IMPORTANT: 60-second HRV epochs are ultra-short-term, not conventional five-minute short-term records. SDNN and RMSSD estimates may be less reliable and cannot be treated as equivalent to five-minute norms.\n- Comparisons are descriptive only. No p-values or claims about stress biomarkers; protocol order, breathing, artifacts, participant IDs, and missing data require confirmation.\n- Figures showing ECG–PPG difference are exploratory, **not** evidence of validated method agreement. Bland–Altman limits and bias need enough independently validated paired observations.\n- Source CSV files are unchanged. Fix errors in upstream peak review and export a new version, then rerun the analysis.\n\n## QC screens by recording/phase\n\n{paired[['recording_id','phase','coverage_s_ecg','coverage_s_ppg','mean_rate_difference_bpm','screen_flag']].round(2).to_markdown(index=False)}\n'''
    (OUTPUT/'QUALITY_AND_INTERPRETATION.md').write_text(report,encoding='utf-8')
    print('\nQC:',paired.screen_flag.value_counts().to_dict());print('Outputs:',OUTPUT)
    return stats,paired

if __name__=='__main__':main()
