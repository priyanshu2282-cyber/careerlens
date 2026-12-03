import React from 'react';
import {list} from '../utils/format.js';
export function ErrorBox({error}){return error?<div className="error" role="alert">{error}{String(error).includes('429')?' — Provider quota reached. Try again after it resets.':''}</div>:null;}
export function Empty({children}){return <div className="empty">{children}</div>}
export function Consent({value,onChange,children}){return <label className="consent"><input type="checkbox" checked={value} onChange={e=>onChange(e.target.checked)}/><span>{children}</span></label>}
export function Tags({items,kind=''}){return <div className="tags">{list(items).map((x,i)=><span className={'tag '+kind} key={i}>{String(x)}</span>)}</div>}
export function Heading({eyebrow,title,children}){return <header className="pagehead"><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{children}</p></header>}
