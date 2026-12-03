import React from 'react';
import {Heading} from '../components/common.jsx';
import JobGrid from '../components/JobGrid.jsx';
export default function Saved({saved,...props}){return <><Heading eyebrow="SHORTLIST" title="Saved jobs">Keep track of opportunities you want to revisit. Older or removed listings may be unavailable.</Heading><JobGrid jobs={saved} saved={saved} {...props}/></>}
