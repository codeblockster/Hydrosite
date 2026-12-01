'use client';
import dynamic from 'next/dynamic';
export default dynamic(()=>import('./Viewer'),{ssr:false,loading:()=> <p>Opening river map…</p>});
