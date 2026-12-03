export const live=j=>j.source?.startsWith('greenhouse:');
export const date=v=>v?new Date(v).toLocaleString(): '—';
export const fmt=v=>typeof v==='number'?`${v.toFixed(1)}%`:'—';
export const list=v=>Array.isArray(v)?v:[];
