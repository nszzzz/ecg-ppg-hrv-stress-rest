"""BSP ECG/PPG exploratory analysis for all available recording exports.

Usage: python analysis/run_analysis.py
Reads interval exports directly from data/analysis_ready.
Never writes to approved_intervals.csv or interval_audit.csv.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE=Path(__file__).resolve().parent
INPUT=BASE.parent/'data'/'analysis_ready'
OUTPUT=BASE/'results'
PHASES=['REST','STRESS','RECOVERY']
PHASE_RANGE={'REST':(0,60),'STRESS':(60,120),'RECOVERY':(120,180)}
MIN_COVERAGE=45.0  # advisory 75% of each phase; NOT a clinical threshold
MAX_RATE_DIFF=20.0 # advisory bpm difference; NOT a clinical threshold
MAX_RMSSD_DIFF=50.0 # advisory difference in ms; NOT a clinical threshold
MAX_COVERAGE_DIFF=8.0 # advisory seconds mismatch


def load_exports():
    accepted=[]; audits=[]; inventory=[]
    for folder in sorted(INPUT.glob('recording_*')):
        exports=sorted(folder.glob('*/*/approved_intervals.csv'))
        if len(exports)!=1:
            raise ValueError(f'{folder.name}: expected exactly one export revision, got {len(exports)}')
        p=exports[0]; a=p.with_name('interval_audit.csv'); q=p.with_name('quality.json')
        if not (a.exists() and q.exists()):raise ValueError(f'{folder.name}: missing audit or quality report')
        d=pd.read_csv(p); audit=pd.read_csv(a); quality=json.loads(q.read_text(encoding='utf-8'))
        columns=['recording_id','channel','start_index','end_index','start_s','end_s','duration_ms','phase']
        for table in (d,audit):
            if not set(columns+['usable']).issubset(table.columns):raise ValueError(f'Missing columns in {p}')
            if not (table.recording_id==folder.name).all():raise ValueError(f'{folder.name}: record ID mismatch')
        if not d.usable.astype(bool).all():raise ValueError(f'{folder.name}: accepted contains unusable rows')
        audit_good=audit.loc[audit.usable.astype(bool),columns].sort_values(columns).reset_index(drop=True)
        accepted_good=d[columns].sort_values(columns).reset_index(drop=True)
        pd.testing.assert_frame_equal(audit_good,accepted_good,check_dtype=False,check_exact=False,atol=1e-8)
        if not np.allclose((d.end_s-d.start_s)*1000,d.duration_ms,rtol=0,atol=0.01):raise ValueError(f'{folder.name}: duration mismatch')
        if not d.phase.isin(PHASES).all():raise ValueError(f'{folder.name}: invalid accepted phase')
        inventory.append({'recording_id':folder.name,'cleaning_version':p.parent.parent.name,'revision':p.parent.name,
                          'accepted_intervals':len(d),'audit_rows':len(audit),'excluded_intervals':len(audit)-len(d),
                          'validation':quality.get('interval_validation','unspecified'),
                          'ecg_export_status':quality.get('channels',{}).get('ecg',{}).get('status'),
                          'ppg_export_status':quality.get('channels',{}).get('ppg',{}).get('status')})
        accepted.append(d);audits.append(audit)
    if not accepted:raise ValueError(f'No recording exports found in {INPUT}. Run 03_export.py first.')
    return pd.concat(accepted,ignore_index=True),pd.concat(audits,ignore_index=True),pd.DataFrame(inventory)


def metric_table(d,kind='all'):
    rows=[]
    for (rid,ch,phase),g in d.groupby(['recording_id','channel','phase']):
        if phase not in PHASES:continue
        g=g.sort_values(['start_s','end_s']).reset_index(drop=True)
        x=g.duration_ms.to_numpy(dtype=float)
        if len(x)==0:continue
        # Consecutive INTERVALS must share the same peak index and timestamp.
        consecutive=((g.start_index.to_numpy()[1:]==g.end_index.to_numpy()[:-1]) &
                     (np.abs(g.start_s.to_numpy()[1:]-g.end_s.to_numpy()[:-1])<.0015))
        changes=np.diff(x)[consecutive]
        coverage=x.sum()/1000
        rows.append(dict(recording_id=rid,channel=ch,phase=phase,intervals=len(x),
                         coverage_s=float(coverage),coverage_percent=float(coverage/60*100),
                         mean_rate_bpm=float(60000/x.mean()),
                         sdnn_ms=float(x.std(ddof=1)) if len(x)>1 else np.nan,
                         rmssd_ms=float(np.sqrt(np.mean(changes**2))) if len(changes)>0 else np.nan,
                         rmssd_pairs=int(len(changes)),metric_dataset=kind))
    return pd.DataFrame(rows)


def matched_intervals(d):
    """Retain only complete accepted intervals covered continuously by accepted intervals of OTHER channel.

    This is stricter than comparing separate 60-second phase aggregates; it is NOT
    confirmation that the beats have been manually checked or that true clocks are aligned.
    """
    chunks=[]
    for (rid,phase),both in d.groupby(['recording_id','phase']):
        for ch,other in (('ecg','ppg'),('ppg','ecg')):
            current=both[both.channel==ch].sort_values('start_s')
            target=both[both.channel==other].sort_values('start_s')
            if current.empty or target.empty:continue
            # Merge only adjacent or overlapping accepted intervals; never bridge bad segments.
            blocks=[]
            for s,e in zip(target.start_s,target.end_s):
                if blocks and s<=blocks[-1][1]+0.000001:blocks[-1][1]=max(blocks[-1][1],e)
                else:blocks.append([s,e])
            keep=np.array([any(s>=lo-0.000001 and e<=hi+0.000001 for lo,hi in blocks)
                           for s,e in zip(current.start_s,current.end_s)],dtype=bool)
            if keep.any(): chunks.append(current.loc[keep].copy())
    return pd.concat(chunks,ignore_index=True) if chunks else d.iloc[:0].copy()


def compare_methods(metrics,full_ids):
    keys=['recording_id','phase']
    ecg=metrics[metrics.channel=='ecg'].set_index(keys)
    ppg=metrics[metrics.channel=='ppg'].set_index(keys)
    cols=['coverage_s','intervals','mean_rate_bpm','sdnn_ms','rmssd_ms','rmssd_pairs']
    paired=ecg[cols].join(ppg[cols],how='outer',lsuffix='_ecg',rsuffix='_ppg').reset_index()
    for metric,field in [('rate','mean_rate_bpm'),('sdnn','sdnn_ms'),('rmssd','rmssd_ms')]:
        paired[f'{metric}_difference_ppg_minus_ecg']=paired[f'{field}_ppg']-paired[f'{field}_ecg']
    notes=[]
    for _,r in paired.iterrows():
        issues=[]
        e,p=r.coverage_s_ecg,r.coverage_s_ppg
        if pd.isna(e):issues.append('ECG_MISSING')
        if pd.isna(p):issues.append('PPG_MISSING')
        if pd.notna(e) and e<MIN_COVERAGE:issues.append('ECG_LOW_COVERAGE')
        if pd.notna(p) and p<MIN_COVERAGE:issues.append('PPG_LOW_COVERAGE')
        if pd.notna(e) and pd.notna(p) and abs(e-p)>MAX_COVERAGE_DIFF:issues.append('COVERAGE_MISMATCH')
        if pd.notna(r.rate_difference_ppg_minus_ecg) and abs(r.rate_difference_ppg_minus_ecg)>MAX_RATE_DIFF:issues.append('RATE_DIFFERENCE_REVIEW')
        if pd.notna(r.rmssd_difference_ppg_minus_ecg) and abs(r.rmssd_difference_ppg_minus_ecg)>MAX_RMSSD_DIFF:issues.append('RMSSD_DIFFERENCE_REVIEW')
        notes.append('; '.join(issues) if issues else 'NONE')
    paired['qc_flags']=notes
    paired['provisional_complete_pair']=paired.qc_flags.eq('NONE')
    return paired


def phase_changes(stats):
    rows=[]
    for ch in ['ecg','ppg']:
        subset=stats[stats.channel==ch]
        for metric in ['mean_rate_bpm','sdnn_ms','rmssd_ms']:
            pivot=subset.pivot(index='recording_id',columns='phase',values=metric)
            for first,last in [('REST','STRESS'),('STRESS','RECOVERY'),('REST','RECOVERY')]:
                if not {first,last}.issubset(pivot.columns):continue
                differences=(pivot[last]-pivot[first]).dropna()
                if differences.empty:continue
                for rid,val in differences.items():
                    rows.append(dict(channel=ch,metric=metric,comparison=f'{last}_minus_{first}',recording_id=rid,delta=float(val)))
    return pd.DataFrame(rows)


def plots(stats,paired,changes):
    fig,ax=plt.subplots(figsize=(9,5))
    for rid,g in stats[(stats.channel=='ecg')&(stats.coverage_s>=MIN_COVERAGE)].groupby('recording_id'):
        w=g.set_index('phase').reindex(PHASES)
        ax.plot(PHASES,w.mean_rate_bpm,marker='o',label=rid)
    ax.set(title='ECG mean rate by experimental phase — preliminary',ylabel='Mean heart rate (bpm)')
    ax.legend(ncol=3,fontsize=8);fig.tight_layout();fig.savefig(OUTPUT/'fig_01_ecg_mean_rate.png',dpi=180);plt.close(fig)
    for metric in ['sdnn_ms','rmssd_ms']:
        fig,ax=plt.subplots(figsize=(8,5))
        for ch in ['ecg','ppg']:
            good=stats[(stats.channel==ch)&(stats.coverage_s>=MIN_COVERAGE)]
            grouped=good.groupby('phase')[metric].median().reindex(PHASES)
            ax.plot(PHASES,grouped,marker='o',label=f'{ch.upper()} (median; variable n)')
        ax.set(title=f'{metric.upper()} by phase — exploratory only',ylabel='ms');ax.legend()
        fig.tight_layout();fig.savefig(OUTPUT/f'fig_02_{metric}_medians.png',dpi=180);plt.close(fig)
    for metric in ['rate','rmssd']:
        y=paired[f'{metric}_difference_ppg_minus_ecg']
        fig,ax=plt.subplots(figsize=(8,5))
        for phase in PHASES:
            pts=paired[paired.phase==phase]
            ax.scatter(pts.recording_id,pts[f'{metric}_difference_ppg_minus_ecg'],label=phase)
        ax.axhline(0,ls='--',linewidth=1)
        ax.tick_params(axis='x',labelrotation=50)
        ax.set(title=f'PPG − ECG {metric.upper()} differences (flagged values retained)',ylabel='bpm' if metric=='rate' else 'ms')
        ax.legend();fig.tight_layout();fig.savefig(OUTPUT/f'fig_03_{metric}_difference.png',dpi=180);plt.close(fig)


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    d,a,inventory=load_exports()
    inventory.to_csv(OUTPUT/'recording_inventory.csv',index=False)
    reasons=a.assign(reason=a.exclusion_reason.fillna('accepted'))
    reasons.groupby(['recording_id','channel','reason']).size().rename('n').reset_index().to_csv(OUTPUT/'interval_audit_reasons.csv',index=False)
    stats=metric_table(d)
    stats.to_csv(OUTPUT/'phase_metrics_all.csv',index=False,float_format='%.5f')
    paired=compare_methods(stats,inventory.recording_id.tolist())
    paired.to_csv(OUTPUT/'method_comparison_qc.csv',index=False,float_format='%.5f')
    matched=matched_intervals(d)
    matched_stats=metric_table(matched,'matched_accepted_time')
    matched_stats.to_csv(OUTPUT/'phase_metrics_matched_windows.csv',index=False,float_format='%.5f')
    matched_pairs=compare_methods(matched_stats,inventory.recording_id.tolist()) if not matched_stats.empty else pd.DataFrame()
    matched_pairs.to_csv(OUTPUT/'method_comparison_matched_windows.csv',index=False,float_format='%.5f')
    changes=phase_changes(stats)
    changes.to_csv(OUTPUT/'phase_changes_per_recording.csv',index=False,float_format='%.5f')
    phase_summary=changes.groupby(['channel','metric','comparison']).delta.agg(n_recordings='count',mean_delta='mean',median_delta='median',positive_count=lambda x:(x>0).sum()).reset_index()
    phase_summary.to_csv(OUTPUT/'phase_change_summary.csv',index=False,float_format='%.5f')
    plots(stats,paired,changes)
    ecg_hr=phase_summary[(phase_summary.channel=='ecg')&(phase_summary.metric=='mean_rate_bpm')&(phase_summary.comparison=='STRESS_minus_REST')]
    result=ecg_hr.iloc[0] if not ecg_hr.empty else None
    summary_line=(f"ECG stress minus rest: mean {result.mean_delta:+.2f} bpm across {int(result.n_recordings)} recording IDs; {int(result.positive_count)} increased." if result is not None else 'Insufficient ECG phase pairs to calculate stress minus rest.')
   
    print(f'Loaded {len(inventory)} recordings.')
    print(f'Accepted intervals: {len(d)} out of {len(a)}')
    print(summary_line)

    print('QC flags:', paired.qc_flags.value_counts().to_dict())

    return stats, paired

if __name__=='__main__':main()
