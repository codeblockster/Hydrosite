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
  const [dark, setDark] = useState(true);
  const dialog = useRef<HTMLDialogElement>(null);
  const features = basins.data?.features;
  const active = features?.find(f => f.properties.basin_id === selected);
  const scope = active ? (selected.includes('OTHER') ? selected : active.properties.basin_name) : 'All Nepal';
  const total = features?.reduce((n, f) => n + f.properties.nepal_reaches, 0);
  const model = status.data;
  const failed = basins.failed || status.failed;
  const metrics = [
    ['River basins', features?.length, 'water', 'National inventory', ''],
    ['River reaches', total, 'river', 'Across all basins', 'teal'],
    ['Proxy labels', model?.labels, 'feasibility', 'Training data', 'orange'],
    ['Discharge records', model?.observed_discharge_records, 'sources', 'Measured observations', 'red']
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
      <div className="card-title-block">
        <div className="map-title-row"><h2 className="card-title">{selected ? scope : 'Nepal opportunity atlas'}</h2>
          {active && !active.geometry && <span>Boundary unavailable</span>}</div>
        <p className="card-kicker">River network · Basin boundaries · Strahler order</p>
      </div>
      <div className="map-header-actions">
        {selected && <button className="text-link" onClick={() => select('')}>All Nepal</button>}
        <button className="button button-secondary button-small" onClick={overview ? () => navigate('River atlas') : search}>
          <HydroIcon name="locate" size={16}/>{overview ? 'Open atlas' : 'Find basin'}
        </button>
      </div>
    </div>
    <Map basins={basins.data} selected={selected} revision={revision}/>
  </section>;

  return <div className="app-shell">
    <aside className="sidebar" aria-label="Main navigation">
      <div className="brand-lockup">
        <div className="brand-mark"><HydroIcon name="brand" size={27}/></div>
        <div className="brand-copy"><div className="brand-title">HYDROSITE</div><div className="brand-subtitle">FEASIBILITY INTELLIGENCE</div></div>
      </div>
      <div className="sidebar-section-label">Workspace</div>
      <nav className="nav-list">{nav()}</nav>
      <div className="sidebar-bottom">
        <div className="sidebar-section-label">Basin coverage</div>
        <div className="workspace-card">
          <div className="workspace-top"><span>Tier B basins</span><span>{model?.tier_counts.B ?? '—'}</span></div>
          <div className="workspace-meter"><span style={{width: features?.length && model ? (model.tier_counts.B ?? 0) / features.length * 100 + '%' : '0%'}}/></div>
          <div className="workspace-foot"><span>Tier C basins</span><span>{model?.tier_counts.C ?? '—'}</span></div>
        </div>
        <div className="side-user"><div className="avatar">NP</div><div className="side-user-copy"><div className="side-user-name">Nepal workspace</div><div className="side-user-role">Local screening data</div></div></div>
      </div>
    </aside>
    <div className="app-main">
      <header className="topbar">
        <div className="breadcrumb"><span>HydroSite</span>›<strong>{view}</strong></div>
        <button className="topbar-search" onClick={search}><HydroIcon name="locate" size={16}/><span className="topbar-search-label">Search river basins…</span><kbd className="keycap">Ctrl K</kbd></button>
        <div className="topbar-actions">
          <div className="network-pill"><i className={failed ? 'network-dot offline' : 'network-dot'}/>{failed ? 'Data unavailable' : features && model ? 'Data connected' : 'Connecting…'}</div>
          <button className="icon-button" aria-label="Toggle dark theme" aria-pressed={dark} onClick={() => {
            document.documentElement.dataset.theme = dark ? 'light' : 'dark';
            setDark(!dark);
          }}><HydroIcon name="appearance" size={19}/></button>
        </div>
      </header>
      <main className="content" id="main-content">
        <div className="view-frame" key={view}>
          <div className="page-heading">
            <div><div className="eyebrow"><span className="eyebrow-dot"/> Nepal · hydropower intelligence</div>
              <h1 className="page-title">{overview ? 'Hydropower screening across Nepal' : view}</h1>
              <p className="page-subtitle">{overview ? 'Explore river basins, inspect individual reaches and review screening results.' :
                view === 'Data status' ? 'National model coverage and validation' : scope}</p></div>
            <div className="page-heading-actions">
              <span className="simulation-disclaimer"><HydroIcon name="simulation" size={14}/>Exploratory screening</span>
              <button className="button button-primary" onClick={view === 'River atlas' ? () => navigate('Candidates') : search}>
                <HydroIcon name="analysis" size={17}/>{view === 'River atlas' ? 'View candidates' : 'Explore basins'}</button>
            </div>
          </div>
          {failed && <div role="alert">Some data could not load. <button className="link" onClick={() => {
            if (basins.failed) basins.retry();
            if (status.failed) status.retry();
          }}>Retry</button></div>}
          {(overview || view === 'Data status') && <section className="metrics-grid" aria-label="National screening summary">
            {metrics.map(([label,value,icon,caption,tone]) => <article className="metric-card" key={label}>
              <div className="metric-top"><span>{label}</span><span className={'metric-icon ' + tone}><HydroIcon name={icon} size={22}/></span></div>
              <div className="metric-value-row"><span className="metric-value">{value == null ? '—' : numbers.format(value)}</span></div>
              <div className="metric-caption">{caption}</div>
            </article>)}
          </section>}
          {overview && <div className="dashboard-grid">
            {atlas}
            <aside className="dashboard-side">
              <section className="surface-card side-panel"><DataStatus status={status}/></section>
              <section className="surface-card side-panel">
                <div className="panel-heading"><div><h2 className="card-title">Largest river networks</h2><p className="card-kicker">Ranked by reach count</p></div>
                  <button className="text-link" onClick={search}>View all →</button></div>
                {features?.slice().sort((a,b) => b.properties.nepal_reaches - a.properties.nepal_reaches).slice(0,5).map(({properties:b},i) =>
                  <button className="network-row" key={b.basin_id} onClick={() => select(b.basin_id)}>
                    <span>{i+1}</span><strong>{b.basin_id.includes('OTHER') ? b.basin_id : b.basin_name}</strong><span>{numbers.format(b.nepal_reaches)}</span>
                  </button>)}
              </section>
            </aside>
          </div>}
          {view === 'River atlas' && <div className="full-atlas">{atlas}</div>}
          {view === 'Candidates' && <Candidates selected={selected} select={select}/>}
          {view === 'Data status' && <section className="surface-card section-card"><DataStatus status={status}/>
            <p>Training status describes the model. Each reach separately identifies whether an ML prediction is available.</p></section>}
          {warning}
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
