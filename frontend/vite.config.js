import {defineConfig, loadEnv} from 'vite';

export default defineConfig(({command, mode}) => {
  if (command !== 'build') return {};
  const env = loadEnv(mode, process.cwd(), 'VITE_');
  let origin;
  try {
    const url = new URL(env.VITE_API_URL);
    if (url.protocol !== 'https:' || url.username || url.password || url.href !== url.origin + '/') throw Error();
    if (['localhost','127.0.0.1','[::1]'].includes(url.hostname)) throw Error();
    origin = url.origin;
  } catch {
    throw new Error('Set VITE_API_URL to the public HTTPS API origin before building.');
  }
  return {plugins: [{name:'api-content-policy', transformIndexHtml() {
    return [{tag:'meta', attrs:{'http-equiv':'Content-Security-Policy',
      content:"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' " + origin + "; object-src 'none'; base-uri 'none'; form-action 'self'"}, injectTo:'head-prepend'}];
  }}]};
});
