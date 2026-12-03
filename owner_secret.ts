// 把「只給歐大看」的資料加密，貼進頁面的 data-ct / data-iv（網頁原始碼裡只看得到亂碼）。
// 用法（E-mail 只在這台電腦用，不要寫進 repo）：
//   deno run owner_secret.ts 歐大的E-mail '{"capital":"https://...","kgi":"https://..."}'
// 網頁端：歐大登入時 site.js 用同樣方法從 E-mail 算出金鑰，存在那台瀏覽器（localStorage jo-owner-k），再解開。
const [email, json] = Deno.args;
if (!email || !json) { console.error("用法：deno run owner_secret.ts <E-mail> '<JSON>'"); Deno.exit(1); }
JSON.parse(json);
const enc = new TextEncoder();
const base = await crypto.subtle.importKey("raw", enc.encode(email.trim().toLowerCase()), "PBKDF2", false, ["deriveKey"]);
const key = await crypto.subtle.deriveKey(
  { name: "PBKDF2", salt: enc.encode("joption-owner-v1"), iterations: 150000, hash: "SHA-256" },
  base, { name: "AES-GCM", length: 256 }, false, ["encrypt"]);
const iv = crypto.getRandomValues(new Uint8Array(12));
const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, enc.encode(json)));
const b64 = (u: Uint8Array) => btoa(String.fromCharCode(...u));
console.log(`data-ct="${b64(ct)}" data-iv="${b64(iv)}"`);
