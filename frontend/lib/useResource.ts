import { useEffect, useState } from 'react';

export function useResource<T>(load: (signal: AbortSignal) => Promise<T>) {
  const [attempt, setAttempt] = useState(0);
  const [data, setData] = useState<T>();
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setData(undefined);
    setFailed(false);
    const request = new AbortController();
    load(request.signal).then(result => {
      if (!request.signal.aborted) setData(result);
    }).catch(() => {
      if (!request.signal.aborted) setFailed(true);
    });
    return () => request.abort();
  }, [load, attempt]);

  function retry() {
    setFailed(false);
    setAttempt(value => value + 1);
  }
  return { data, failed, retry };
}

export type Resource<T> = ReturnType<typeof useResource<T>>;
