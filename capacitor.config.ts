import type { CapacitorConfig } from '@capacitor/cli';

// 這個版本庫有兩個 App，各有自己的原生專案資料夾和網頁資料夾：
// - 塔防《王國防線》（預設）：android/、ios/，網頁在 dist-app（npm run build:app）
// - 《星墜殘響》（環境變數 CAP_APP=starfall）：android-starfall/、ios-starfall/，網頁在 dist-starfall-app（npm run build:starfall-app）
// npx cap sync / add / open 之前設好 CAP_APP 就會對到那一個；npm run cap:starfall -- sync android 會幫你設。
// App ID 上架之後不能改。《星墜殘響》的還沒上架，要換就改這裡和兩個原生專案裡的同一個字串（見 STARFALL_README.md「App」）。

const kingdomBastion: CapacitorConfig = {
  appId: 'com.chiangclawd.kingdombastion',
  appName: '王國防線',
  webDir: 'dist-app',
  backgroundColor: '#120d08',
  android: {
    backgroundColor: '#120d08',
  },
  ios: {
    backgroundColor: '#120d08',
    contentInset: 'never',
  },
};

const starfallEcho: CapacitorConfig = {
  appId: 'com.chiangclawd.starfallecho',
  appName: '星墜殘響',
  webDir: 'dist-starfall-app',
  backgroundColor: '#070d18',
  android: {
    path: 'android-starfall',
    backgroundColor: '#070d18',
  },
  ios: {
    path: 'ios-starfall',
    backgroundColor: '#070d18',
    contentInset: 'never',
  },
};

export default process.env.CAP_APP === 'starfall' ? starfallEcho : kingdomBastion;
