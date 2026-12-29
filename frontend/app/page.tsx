'use client';
import { useEffect, useRef, useState } from 'react';
import Map from '../components/Map/MapContainer';
import Sidebar from '../components/Sidebar/Sidebar';
import DataStatus from '../components/Sidebar/DataStatus';
import Candidates from '../components/Candidates';
import WarningBanner from '../components/ui/WarningBanner';
import { HydroIcon } from '../components/ui/hydro-icon';
import { api } from '../lib/api';
import { useResource } from '../lib/useResource';

const views = {
  Overview: 'overview', 'River atlas': 'river', Candidates: 'sites', 'Data status': 'sources'
} as const;
type View = keyof typeof views;
const numbers = new Intl.NumberFormat('en');

export default function Home() {
  const basins = useResource(api.basins);
  const status = useResource(api.status);
  const [view, setView] = useState<View>('Overview');
  const [selected, setSelected] = useState('');
  const [revision, setRevision] = useState(0);
  const [dark, setDark] = useState(false);
  useEffect(() => {
    if (localStorage.getItem('hydrosite-theme') === 'dark') {
      document.documentElement.dataset.theme = 'dark';
      setDark(true);
    }
  }, []);
  const dialog = useRef<HTMLDialogElement>(null);
  const features = basins.data?.features;
  const active = features?.find(f => f.properties.basin_id === selected);
  const scope = active ? (selected.includes('OTHER') ? selected : active.properties.basin_name) : 'All Nepal';
  const total = features?.reduce((n, f) => n + f.properties.nepal_reaches, 0);
  const model = status.data;
  const failed = basins.failed || status.failed;
  const networks = features?.filter(f=>!f.properties.basin_id.includes('OTHER'))
    .sort((a,b)=>b.properties.nepal_reaches-a.properties.nepal_reaches).slice(0,6);
  const metrics = [
    ['Basins',features?.length],['River reaches',total],['Gauge readings',model?.observed_discharge_records]
  ] as const;

  function search() {
    dialog.current?.showModal();
    dialog.current?.querySelector('input')?.focus();
  }
  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        search();
      }
    }
    window.addEventListener('keydown', shortcut);
    return () => window.removeEventListener('keydown', shortcut);
  }, []);
  function navigate(next: View) {
    setView(next);
    window.scrollTo(0, 0);
  }
  function select(id: string) {
    setSelected(id);
    setRevision(n => n + 1);
    dialog.current?.close();
    navigate('River atlas');
  }
  function nav(mobile = false) {
    return (Object.keys(views) as View[]).map(key =>
      <button key={key} className={`${mobile ? '' : 'nav-item'} ${view === key ? 'active' : ''}`}
        aria-label={key} title={key} aria-current={view === key ? 'page' : undefined} onClick={() => navigate(key)}>
        <span className={mobile ? 'mobile-nav-icon' : 'nav-icon'}><HydroIcon name={views[key]} size={20}/></span>
        <span className={mobile ? '' : 'nav-label'}>{key}</span>
      </button>);
  }
  const warning = <WarningBanner status={model} failed={status.failed}/>;
  const overview = view === 'Overview';
  const atlas = <section className="surface-card map-card" aria-label="River atlas">
    <div className="map-card-header">
      <strong>{selected ? scope : 'National network'}</strong>
      <span className="map-caption">Color by score · Width by order</span>
      {selected && <button className="text-link" onClick={() => select('')}>All Nepal</button>}
      <button className="text-link" onClick={overview ? () => navigate('River atlas') : search}>
        {overview ? 'Expand map ↗' : 'Find basin'}</button>
    </div>
    <Map basins={basins.data} selected={selected} revision={revision}/>
  </section>;

  return <div className="app-shell">
    <div className="app-main">
      <header className="topbar">
        <button className="wordmark" onClick={()=>navigate('Overview')} aria-label="HydroSite home">
          <svg viewBox="0 0 44 38" width="42" height="36" fill="none" stroke="currentColor" strokeWidth="2.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M2 21 16 5l9 11 6-7 11 13M3 27q9-7 19-2t19-1M7 32q7-5 15-1t15-1M13 19l4-5 5 6"/>
          </svg>HydroSite
        </button>
        <nav className="nav-list" aria-label="Main navigation">{nav()}</nav>
        <button aria-label="Find a basin" className="topbar-search" onClick={search}><HydroIcon name="locate" size={18}/><span className="topbar-search-label">Find a basin</span><kbd className="keycap">Ctrl K</kbd></button>
        <div className="topbar-actions">
          <button className="icon-button" aria-label="Toggle dark theme" aria-pressed={dark} onClick={() => {
            document.documentElement.dataset.theme = dark ? 'light' : 'dark';
            localStorage.setItem('hydrosite-theme',document.documentElement.dataset.theme);
            setDark(!dark);
          }}><HydroIcon name="appearance" size={19}/></button>
        </div>
      </header>
      <main className="content" id="main-content">
        <div className="view-frame" key={view}>
          <div className="page-heading">
            <div>
              <h1 className="page-title">{overview ? 'Nepal river atlas' : view}</h1>
              <p className="page-subtitle">{overview ? 'Explore river reaches and compare hydropower estimates.' :
                view === 'Data status' ? 'Network coverage, observations and model validation' : scope}</p>
            </div>
            {overview ? <dl className="stat-line">{metrics.map(([label,value])=><div key={label}>
              <dt>{label}</dt><dd>{value==null?'—':numbers.format(value)}</dd>
            </div>)}</dl> : <button className="button button-primary" onClick={view==='River atlas'?()=>navigate('Candidates'):search}>
                {view==='River atlas'?'View candidates':'Find a basin'}</button>}
          </div>
          {failed && <div role="alert">Some data could not load. <button className="link" onClick={() => {
            if (basins.failed) basins.retry();
            if (status.failed) status.retry();
          }}>Retry</button></div>}
          {overview && <div className="dashboard-grid">
            {atlas}
            <aside className="dashboard-side">
              <div className="panel-heading"><h2 className="card-title">Basin index</h2><span>Reaches</span></div>
              {networks?.map(({properties:b},i)=>
                <button className="network-row" key={b.basin_id} onClick={()=>select(b.basin_id)}>
                  <span>{String(i+1).padStart(2,'0')}</span>
                  <strong>{b.basin_name}</strong><span>{numbers.format(b.nepal_reaches)}</span>
                  <i><em style={{width:100*b.nepal_reaches/Math.max(1,networks[0].properties.nepal_reaches)+'%'}}/></i>
                </button>)}
              {!networks && <p role="status">{basins.failed?'Basin data unavailable':'Loading basins…'}</p>}
              <button className="button button-primary" onClick={search}>Browse all basins <span>→</span></button>
            </aside>
          </div>}
          {view === 'River atlas' && <div className="full-atlas">{atlas}</div>}
          {view === 'Candidates' && <Candidates key={selected} selected={selected} select={select}/>}
          {view === 'Data status' && <section className="surface-card section-card"><DataStatus status={status}/>
            <p>{total?.toLocaleString('en')} reaches intersect Nepal. The proxy training network includes upstream reaches across borders.</p>
            {!!model?.gauge_audit?.length && <section className="data-status">
              <h3>Daily gauge observations · 2016–2019</h3>
              <p>Q40 and Q95 show the flows equalled or exceeded on 40% and 95% of available days. Missing days are excluded. Source verification is pending.</p>
              <a className="link" download="gauge-summary-2016-2019-preliminary.csv"
                href={'data:text/csv;charset=utf-8,' + encodeURIComponent([
                  'station_id,reach_id,available_days,missing_or_flagged_days,q40_m3s,q95_m3s',
                  ...model.gauge_audit.map(g => [g.station_id,g.reach_id,g.days,g.missing_days,g.q40_m3s,g.q95_m3s].join(','))
                ].join('\r\n'))}>Download preliminary gauge summary (CSV)</a>
              {model.gauge_audit.map(g => <details key={g.station_id} open>
                <summary>{g.name} · {g.station_id}</summary>
                <dl className="measurements">
                  <div><dt>Matched reach</dt><dd>{g.reach_id}</dd></div>
                  <div><dt>Available days</dt><dd>{numbers.format(g.days)}</dd></div>
                  <div><dt>Missing or flagged days</dt><dd>{g.missing_days}</dd></div>
                  <div><dt>Q40</dt><dd>{g.q40_m3s.toFixed(1)} m³/s</dd></div>
                  <div><dt>Q95</dt><dd>{g.q95_m3s.toFixed(1)} m³/s</dd></div>
                  {g.glofas && <>
                    <div><dt>GloFAS v4 Q40</dt><dd>{g.glofas.modeled_q40.toFixed(1)} m³/s</dd></div>
                    <div><dt>GloFAS v4 Q95</dt><dd>{g.glofas.modeled_q95.toFixed(1)} m³/s</dd></div>
                    <div><dt>Daily Nash–Sutcliffe efficiency</dt><dd>{g.glofas.nse.toFixed(3)}</dd></div>
                    <div><dt>GloFAS bias relative to gauge</dt><dd>{g.glofas.bias_pct.toFixed(1)}%</dd></div>
                  </>}
                </dl>
              </details>)}
            </section>}
            <p>Training status describes the model. Each reach separately identifies whether an ML prediction is available.</p></section>}
          <div className="notes">{warning}{view!=='Data status' && <button className="text-link" onClick={()=>navigate('Data status')}>Data status →</button>}</div>
        </div>
      </main>
    </div>
    <nav className="mobile-bottom-nav" aria-label="Mobile navigation">{nav(true)}</nav>
    <dialog ref={dialog} className="inventory" aria-label="Basin inventory">
      <button className="icon-button" aria-label="Close inventory" onClick={() => dialog.current?.close()}>×</button>
      <Sidebar basins={basins} status={status} selected={selected} select={select}/>
    </dialog>
  </div>;
}
