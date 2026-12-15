import type { Status } from '../../lib/types';

export default function WarningBanner({ status, failed }: { status?: Status; failed: boolean }) {
  return <footer className="validation" role="status">
    {status ? (status.independently_validated ? 'Model independently validated.' : <><strong>Exploratory screening</strong><span>Suitability predictions have no independent validation.</span></>)
      : failed ? 'Validation status unknown. See Data status in the inventory.' : 'Checking validation status…'}
  </footer>;
}
