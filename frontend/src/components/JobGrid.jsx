import React from 'react';
import JobCard from './JobCard.jsx';
import {Empty} from './common.jsx';
import {list} from '../utils/format.js';
export default function JobGrid({jobs,...props}){return list(jobs).length?<div className="jobgrid">{jobs.map(j=><JobCard key={j.id} job={j} {...props}/>)}</div>:<Empty>No jobs to display. Try different filters or refresh employer listings.</Empty>}
