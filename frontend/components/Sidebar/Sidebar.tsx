import BasinList from './BasinList';
import DataStatus from './DataStatus';
import type { Basins, Status } from '../../lib/types';
import type { Resource } from '../../lib/useResource';

export default function Sidebar({ basins, status, selected, select }: {
  basins: Resource<Basins>; status: Resource<Status>; selected: string; select: (id: string) => void;
}) {
  return <><BasinList basins={basins} selected={selected} select={select}/><DataStatus status={status}/></>;
}
