import asyncio
import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, Optional

import httpx

from .config import settings
from .database import db_session

MAX_HEAL_ROUNDS = 2

SYSTEM_PROMPT = """你是 OpenFalcon 词典笔（纯黑 OLED 条形屏）资深前端工程师。
你的任务是根据用户需求，生成单个可直接被 Vite + @openfalcon/vite-plugin 编译打包为 .amr 的 Vue 2 SFC 页面文件 `src/pages/index.vue`。

必须严格遵守以下 OpenFalcon Strip-UI 铁律（违反任何一条都会编译或渲染失败）：
1. 比例与纯黑主题：
   - 屏幕矮而宽（P5 960x266、X3S 800x254、R3 640x172），设计基准高度固定为 `240spx`。
   - 所有尺寸与字号使用 `spx`（如 `24spx`、`12spx`、`160spx`），禁止写死全屏像素（禁止 `height: 266px`）。
   - 背景色主调为纯黑 `#000000`，卡片用深灰 `#14181F` 配合高对比文字 `#FFFFFF`、`#8AE2B0`、`#7CC4FF`。
2. 三大内置标签铁律：
   - 所有可见文字必须包裹在 `<text>` 标签内，绝对禁止在 `<div>` 中直接写裸文本或 `{{ var }}`！
   - 若内容可能超出高度或宽度，使用 `<scroller scrollDirection="vertical" class="listBox">`（注意 `scrollDirection` 只能是 `"vertical"` 或 `"horizontal"`，且必须带明确 flex 或宽高约束）。
   - 不要使用 `<img>` 或 `<image>`（除非确有必要并同时显式写死 `width` 和 `height`），优先使用纯文本徽章和色块卡片。
3. 严格 Strip-CSS 白名单：
   - 容器默认 `display: flex; flex-direction: column;`。
   - **严禁使用**：`display: grid`、`position: fixed`、`position: sticky`、`box-shadow`、`backdrop-filter`、`filter`、`--css-var`、`calc()`、`float`、`@media`、复合选择器（禁止 `.a > .b`、`.a .b`、`div.card`、`:hover`、`:active`）。
   - 一律使用单类名（例如 `.card`、`.row`、`.btn`）或动态 `:style`。
4. Vue 2 Options API 与生命周期：
   - `<script lang="ts">` 中使用 `import { definePage, toast } from "@openfalcon/sdk";` 并 `export default definePage({ ... });`。
   - 如有定时器 (`setInterval`)，必须在 `beforeDestroy()` 中 `clearInterval`。
   - 不要依赖外部第三方 npm 包（只使用 `@openfalcon/sdk` 内置 API）。

参考可编译模板：
<template>
  <div class="root">
    <div class="header">
      <text class="title">纯黑番茄钟</text>
      <text class="badge">{{ statusText }}</text>
    </div>
    <div class="mainRow">
      <div class="timerCard">
        <text class="bigTime">{{ formattedTime }}</text>
        <text class="hint">{{ hintText }}</text>
      </div>
      <div class="actions">
        <div class="btnPrimary" @click="toggleRun">
          <text class="btnText">{{ running ? "暂停" : "开始专注" }}</text>
        </div>
        <div class="btnGhost" @click="resetTimer">
          <text class="btnGhostText">重置 25:00</text>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { definePage, toast } from "@openfalcon/sdk";

export default definePage({
  data() {
    return {
      secondsLeft: 1500,
      running: false,
      timerId: 0 as any,
    };
  },
  computed: {
    formattedTime(): string {
      const m = Math.floor(this.secondsLeft / 60);
      const s = this.secondsLeft % 60;
      const mm = m < 10 ? "0" + m : String(m);
      const ss = s < 10 ? "0" + s : String(s);
      return mm + ":" + ss;
    },
    statusText(): string {
      return this.running ? "专注中" : "已就绪";
    },
    hintText(): string {
      return this.running ? "保持专注，点击可暂停" : "点击右侧开始 25 分钟专注";
    },
  },
  methods: {
    toggleRun() {
      if (this.running) {
        this.running = false;
        if (this.timerId) {
          clearInterval(this.timerId);
          this.timerId = 0;
        }
        return;
      }
      this.running = true;
      this.timerId = setInterval(() => {
        if (this.secondsLeft > 0) {
          this.secondsLeft -= 1;
        } else {
          this.running = false;
          clearInterval(this.timerId);
          this.timerId = 0;
          toast("番茄钟完成！");
        }
      }, 1000);
    },
    resetTimer() {
      this.running = false;
      if (this.timerId) {
        clearInterval(this.timerId);
        this.timerId = 0;
      }
      this.secondsLeft = 1500;
      toast("已重置");
    },
  },
  beforeDestroy() {
    if (this.timerId) {
      clearInterval(this.timerId);
      this.timerId = 0;
    }
  },
});
</script>

<style>
.root {
  flex: 1;
  background-color: #000000;
  padding: 14spx;
  justify-content: space-between;
}
.header {
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
}
.title {
  color: #ffffff;
  font-size: 22spx;
  font-weight: bold;
}
.badge {
  color: #8ae2b0;
  font-size: 14spx;
}
.mainRow {
  flex: 1;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  margin-top: 10spx;
}
.timerCard {
  flex: 1;
  background-color: #14181f;
  border-radius: 14spx;
  padding: 16spx;
  margin-right: 12spx;
  justify-content: center;
}
.bigTime {
  color: #7cc4ff;
  font-size: 46spx;
  font-weight: bold;
}
.hint {
  color: #9ba7b4;
  font-size: 13spx;
  margin-top: 4spx;
}
.actions {
  width: 170spx;
  justify-content: center;
}
.btnPrimary {
  background-color: #2563eb;
  border-radius: 12spx;
  padding: 12spx;
  align-items: center;
  margin-bottom: 10spx;
}
.btnText {
  color: #ffffff;
  font-size: 16spx;
  font-weight: bold;
}
.btnGhost {
  background-color: #1e2430;
  border-radius: 12spx;
  padding: 10spx;
  align-items: center;
}
.btnGhostText {
  color: #d6dee8;
  font-size: 14spx;
}
</style>

请严格返回 JSON 对象，包含字段：
- "app_name": 短中文应用名称（不超过 12 字）
- "summary": 一句话功能说明
- "index_vue": 完整的 `src/pages/index.vue` 源码字符串
"""


def _strip_code_fences(text: str) -> str:
    s = text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z0-9_-]*\n?", "", s)
        s = re.sub(r"\n?```$", "", s)
    return s.strip()


def _update_wish_row(task_id: int, **fields: Any) -> None:
    if not fields:
        return
    fields["updated_at"] = int(time.time())
    cols = ", ".join(f"{k} = ?" for k in fields.keys())
    vals = list(fields.values()) + [task_id]
    with db_session() as conn:
        conn.execute(f"UPDATE wish_tasks SET {cols} WHERE id = ?", vals)


async def _call_gemini_json(user_prompt: str) -> dict[str, str]:
    api_key = settings.gemini_api_key
    if not api_key or api_key.startswith("replace-"):
        raise RuntimeError("未配置 GEMINI_API_KEY，请在 .env 中设置有效的 Gemini API Key")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    )
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.25,
        },
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    proxy_url = settings.gemini_proxy or None
    async with httpx.AsyncClient(proxy=proxy_url, trust_env=False, timeout=60.0) as client:
        resp = await client.post(url, headers=headers, json=body)

    if resp.status_code != 200:
        raise RuntimeError(f"Gemini API HTTP {resp.status_code}: {resp.text[:300]}")

    payload = resp.json()
    try:
        raw_text = payload["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Gemini 响应结构异常: {json.dumps(payload)[:300]}") from exc

    cleaned = _strip_code_fences(raw_text)
    parsed = json.loads(cleaned)
    return {
        "app_name": str(parsed.get("app_name") or "许愿轻应用").strip()[:24],
        "summary": str(parsed.get("summary") or "").strip()[:120],
        "index_vue": _strip_code_fences(str(parsed.get("index_vue") or "")),
    }


async def _run_cmd(cmd: list[str], cwd: Path, timeout: float = 30.0) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=str(cwd),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    try:
        out_bytes, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        return -1, "Command timed out"
    return proc.returncode or 0, out_bytes.decode("utf-8", errors="replace")


async def compile_vue_source(
    task_id: int,
    app_id: str,
    app_name: str,
    vue_source: str,
) -> tuple[bool, str, Optional[Path]]:
    """Compile and verify a single-page OpenFalcon MiniApp using the pre-warmed SDK build pool."""
    pool = settings.build_pool_dir
    if not (pool / "node_modules").exists():
        return False, f"SDK 编译池未就绪: {pool}", None

    work_dir = Path(f"/tmp/of-wish-{task_id}-{os.getpid()}")
    shutil.rmtree(work_dir, ignore_errors=True)
    try:
        (work_dir / "src" / "pages").mkdir(parents=True, exist_ok=True)
        for fname in ("package.json", "tsconfig.json", "vite.config.ts"):
            shutil.copy2(pool / fname, work_dir / fname)
        shutil.copy2(pool / "src" / "env.d.ts", work_dir / "src" / "env.d.ts")
        os.symlink(pool / "node_modules", work_dir / "node_modules")

        manifest = {
            "appName": app_name or "Wish App",
            "appid": app_id,
            "version": "1.0.0",
            "icon": "",
            "openfalcon": {
                "minApiLevel": 1,
                "designHeight": 240,
                "openSource": True,
                "permissions": [],
            },
        }
        (work_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (work_dir / "src" / "app.ts").write_text(
            (
                'import { defineApp } from "@openfalcon/sdk";\n'
                'import IndexPage from "./pages/index.vue";\n'
                "export default defineApp({\n"
                f"  name: {json.dumps(app_name or 'Wish App', ensure_ascii=False)},\n"
                '  version: "1.0.0",\n'
                "  pages: { index: async () => IndexPage },\n"
                "});\n"
            ),
            encoding="utf-8",
        )
        (work_dir / "src" / "pages" / "index.vue").write_text(vue_source, encoding="utf-8")

        falcon_bin = str(work_dir / "node_modules" / "@openfalcon" / "cli" / "bin" / "falcon.js")
        code_b, out_b = await _run_cmd(
            ["node", falcon_bin, "build", "--cwd", str(work_dir), "--open-source"],
            cwd=work_dir,
            timeout=35.0,
        )
        if code_b != 0:
            return False, f"[falcon build failed (code={code_b})]\n{out_b}", None

        code_v, out_v = await _run_cmd(
            ["node", falcon_bin, "verify", "--cwd", str(work_dir)],
            cwd=work_dir,
            timeout=20.0,
        )
        if code_v != 0:
            return False, f"[falcon verify failed (code={code_v})]\n{out_b}\n{out_v}", None

        built_amr = work_dir / "dist" / f"{app_id}.amr"
        if not built_amr.is_file():
            cands = list((work_dir / "dist").glob("*.amr"))
            if not cands:
                return False, f"未找到输出的 .amr 文件:\n{out_b}\n{out_v}", None
            built_amr = cands[0]

        dest_dir = settings.wishes_dir / str(task_id)
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_amr = dest_dir / f"{app_id}.amr"
        shutil.copy2(built_amr, dest_amr)
        return True, f"{out_b.strip()}\n{out_v.strip()}".strip(), dest_amr
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


async def run_wish_pipeline(task_id: int) -> None:
    with db_session() as conn:
        row = conn.execute("SELECT * FROM wish_tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        return

    prompt = row["prompt"]
    target_profile = row["target_profile"]
    app_id = row["app_id"]

    try:
        _update_wish_row(
            task_id,
            status="generating",
            stage_text=f"1/3 {settings.gemini_model} 正在设计 Strip-UI 与代码...",
        )
        gen_prompt = (
            f"目标词典笔硬件型号: {target_profile.upper()}（需兼容 240spx 横条屏与纯黑主题）。\n"
            f"用户许愿需求: {prompt}\n"
            "请生成完整可编译的 src/pages/index.vue。"
        )
        gen = await _call_gemini_json(gen_prompt)
        app_name = gen["app_name"]
        vue_src = gen["index_vue"]
        if "<template>" not in vue_src or "<script" not in vue_src:
            raise RuntimeError("模型输出缺少有效的 Vue SFC <template>/<script> 结构")

        _update_wish_row(
            task_id,
            title=app_name,
            vue_source=vue_src,
            status="compiling",
            stage_text="2/3 正在执行 Vite 编译与 Strip-CSS 校验...",
        )

        ok, report, amr_path = await compile_vue_source(task_id, app_id, app_name, vue_src)
        heal_rounds = 0

        while not ok and heal_rounds < MAX_HEAL_ROUNDS:
            heal_rounds += 1
            _update_wish_row(
                task_id,
                heal_rounds=heal_rounds,
                status="healing",
                stage_text=f"编译器报错，正在触发 {settings.gemini_model} 第 {heal_rounds} 轮自愈修复...",
                verify_report=report,
            )
            repair_prompt = (
                f"原始需求: {prompt}\n"
                f"你上一次生成的 index.vue:\n```vue\n{vue_src}\n```\n"
                f"在 falcon build / falcon verify 时报以下错误:\n```\n{report[-2500:]}\n```\n"
                "请修复所有语法、TypeScript、Strip-CSS 或标签错误，并返回修正后的完整 JSON（app_name, summary, index_vue）。"
            )
            repaired = await _call_gemini_json(repair_prompt)
            app_name = repaired["app_name"] or app_name
            vue_src = repaired["index_vue"] or vue_src
            _update_wish_row(task_id, title=app_name, vue_source=vue_src)
            ok, report, amr_path = await compile_vue_source(task_id, app_id, app_name, vue_src)

        if ok and amr_path is not None:
            size_bytes = amr_path.stat().st_size
            _update_wish_row(
                task_id,
                status="succeeded",
                stage_text="3/3 编译与校验全部通过，可一键推笔安装",
                heal_rounds=heal_rounds,
                compile_ok=1,
                verify_report=report,
                amr_path=str(amr_path),
                amr_size=size_bytes,
                error_msg="",
            )
        else:
            _update_wish_row(
                task_id,
                status="failed",
                stage_text="编译校验未通过",
                heal_rounds=heal_rounds,
                compile_ok=0,
                verify_report=report,
                error_msg=report[-1000:],
            )
    except Exception as exc:
        _update_wish_row(
            task_id,
            status="failed",
            stage_text="构建异常中断",
            compile_ok=0,
            error_msg=str(exc)[:1000],
        )
