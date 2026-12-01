// OpenAI 的金鑰從環境變數 OPENAI_API_KEY 讀，不寫進程式或儲存庫，也不會印出來。
// Windows 上使用者自己設成「使用者」環境變數；App 開著的時候設的，這裡的 shell 還沒繼承到，執行前先在同一個指令裡載入：
//   $env:OPENAI_API_KEY = [Environment]::GetEnvironmentVariable('OPENAI_API_KEY','User')
const key = process.env.OPENAI_API_KEY;
if (!key) console.error('注意：沒有設 OPENAI_API_KEY，請求會被拒絕');
const header = key ? { authorization: `Bearer ${key}` } : {};

export function keyHeader() {
  return header;
}
