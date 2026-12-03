import {useState} from 'react';
export default function useTask(){const [busy,setBusy]=useState(false),[error,setError]=useState(''); const run=async fn=>{if(busy)return;setBusy(true);setError('');try{return await fn();}catch(e){setError(e.message||'Unexpected error');}finally{setBusy(false)}};return {busy,error,run,setError};}
export {useTask};
