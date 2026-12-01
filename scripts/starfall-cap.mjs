// 對《星墜殘響》的 App 下 Capacitor 指令：node scripts/starfall-cap.mjs sync android（或 npm run cap:starfall -- sync ios）
// 這個版本庫有兩個 App，capacitor.config.ts 看環境變數 CAP_APP 決定是哪一個；這裡只是先把它設成 starfall 再叫 cap，
// Windows 和 macOS / Linux 的寫法才會一樣（CI 上直接寫 CAP_APP=starfall npx cap … 也可以）。
import { spawnSync } from 'node:child_process';

const r = spawnSync('npx', ['cap', ...process.argv.slice(2)], { stdio: 'inherit', shell: true, env: { ...process.env, CAP_APP: 'starfall' } });
process.exit(r.status ?? 1);
