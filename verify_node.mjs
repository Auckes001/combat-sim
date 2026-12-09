// 从 HTML 中抽出 MODEL 段，在 Node 里跑一遍，输出 JSON 供交叉验证
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const html = fs.readFileSync(
  path.join(__dirname, "index.html"),
  "utf8"
);

const m = html.match(/\/\* ===== MODEL START ===== \*\/([\s\S]*?)\/\* ===== MODEL END ===== \*\//);
if (!m) { console.error("模型段未找到"); process.exit(1); }
const code = m[1];

const factory = new Function(code + "\nreturn {BASE_LEVEL,defMitigation,critFactor,hitDamage,expectedHit,dps,ttk,simulateKill,quantile};");
const M = factory();

const A = { atk: 1200, mult: 2.4, aps: 1.2, cr: 0.55, cd: 1.8, hp: 62000, def: 1450 };
const B = { atk: 1050, mult: 1.9, aps: 1.4, cr: 0.35, cd: 1.6, hp: 58000, def: 1650 };
const G = { res: 0.10, bonus: 0.25, lvDiff: 0 };

const out = {
  mitigationB: M.defMitigation(B.def, M.BASE_LEVEL + G.lvDiff),
  mitigationA: M.defMitigation(A.def, M.BASE_LEVEL + G.lvDiff),
  critA: M.critFactor(A.cr, A.cd),
  critB: M.critFactor(B.cr, B.cd),
  expectedHitAtoB: M.expectedHit(A, B, G),
  expectedHitBtoA: M.expectedHit(B, A, G),
  dpsA: M.dps(A, B, G),
  dpsB: M.dps(B, A, G),
  ttkAtoB: M.ttk(A, B, G),
  ttkBtoA: M.ttk(B, A, G),
};

// 蒙特卡洛（固定种子不可得，用大样本 + 只做粗校验）
const sA = Array.from(M.simulateKill(A, B, G, 20000)).sort((x, y) => x - y);
out.mcAtoB_p50 = M.quantile(sA, 0.5);
out.mcAtoB_mean = sA.reduce((a, b) => a + b, 0) / sA.length;

fs.writeFileSync(
  path.join(__dirname, "_node_out.json"),
  JSON.stringify(out, null, 2),
  "utf8"
);
console.log(JSON.stringify(out, null, 2));


