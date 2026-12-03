import React, {useState} from 'react';
import {Heading, ErrorBox} from '../components/common.jsx';
import useTask from '../hooks/useTask.js';

export default function Account({api, logout}) {
  const task = useTask();
  const [password, setPassword] = useState('');
  async function exportData() {
    const data = await api('/auth/export');
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type:'application/json'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'careerlens-account.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <><Heading eyebrow="YOUR WORKSPACE" title="Account">Manage your data and signed-in sessions.</Heading>
    <section className="panel"><h2>Your data</h2><p>Download your profile, resume, saved job IDs and chat history.</p>
    <button disabled={task.busy} onClick={() => task.run(exportData)}>Download account data</button>
    <p><a href="/privacy.html" target="_blank" rel="noreferrer">Privacy and demo terms</a></p></section>
    <section className="panel"><h2>Sessions</h2><button disabled={task.busy} onClick={() => task.run(async () => {
      await api('/auth/logout-all', {method:'POST'}); logout();
    })}>Sign out on all devices</button></section>
    <section className="panel"><h2>Delete account</h2><p>This permanently removes your account, resume, saved jobs and chat history from the application database.</p>
    <form onSubmit={e => {e.preventDefault(); if (confirm('Permanently delete your CareerLens account and its saved data?')) task.run(async () => {
      await api('/auth/me', {method:'DELETE', body:{password}}); logout();
    });}}><label>Confirm password<input required type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)}/></label>
    <button className="danger" disabled={!password || task.busy}>Delete my account</button></form></section>
    <ErrorBox error={task.error}/></>;
}
