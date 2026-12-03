import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {safeLink} from '../api.js';
export default function Markdown({content}){return <ReactMarkdown remarkPlugins={[remarkGfm]} skipHtml components={{a:({href,children})=>safeLink(href)?<a href={safeLink(href)} target="_blank" rel="noopener noreferrer">{children}</a>:<span>{children}</span>,img:()=>null}}>{content||''}</ReactMarkdown>}
