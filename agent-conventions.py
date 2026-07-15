#!/usr/bin/env python3
"""
agent-conventions.py — 多 AI 智能体 Rules & Skills & Commands 统一同步工具

功能：从源目录读取统一规范，生成六个 AI 智能体的 rules / skills / commands 配置。
      所有目标均同步全部三种类型，无论该平台是否原生支持该概念。

支持目标：Claude Code, TRAE, Cursor, CodeBuddy, Codex CLI, Kiro

用法：
    python agent-conventions.py                        # 同步所有目标 + 所有类型
    python agent-conventions.py --source ./my-specs    # 指定源目录
    python agent-conventions.py --only rules           # 只同步规则
    python agent-conventions.py --init                 # 初始化模板
    python agent-conventions.py --targets claude,trae  # 只同步指定目标
    python agent-conventions.py --dry-run              # 预览
"""

import os, sys, re, yaml, argparse

# ============================================================================
# 六个智能体全量配置：每个目标都有 rules_dir / skills_dir / commands_dir / root_file
# ============================================================================
TARGETS = {
    "claude": {
        "rules_dir":    ".claude/rules",
        "skills_dir":   ".claude/skills",
        "commands_dir": ".claude/commands",
        "root_file":    "CLAUDE.md",
        "rule_ext":     ".md",
        "skill_ext":    ".md",
        "cmd_ext":      ".md",
        "rule_fmt":     "claude",
        "cmd_fmt":      "claude",
    },
    "trae": {
        "rules_dir":    ".trae/rules",
        "skills_dir":   ".trae/skills",
        "commands_dir": ".trae/commands",
        "root_file":    None,
        "rule_ext":     ".md",
        "skill_ext":    ".md",
        "cmd_ext":      ".md",
        "rule_fmt":     "trae",
        "cmd_fmt":      "trae",
    },
    "cursor": {
        "rules_dir":    ".cursor/rules",
        "skills_dir":   ".cursor/skills",
        "commands_dir": ".cursor/commands",
        "root_file":    None,
        "rule_ext":     ".mdc",
        "skill_ext":    ".md",
        "cmd_ext":      ".md",
        "rule_fmt":     "cursor",
        "cmd_fmt":      "cursor",
    },
    "codebuddy": {
        "rules_dir":    ".codebuddy/rules",
        "skills_dir":   ".codebuddy/skills",
        "commands_dir": ".codebuddy/commands",
        "root_file":    "CODEBUDDY.md",
        "rule_ext":     ".md",
        "skill_ext":    ".md",
        "cmd_ext":      ".md",
        "rule_fmt":     "codebuddy",
        "cmd_fmt":      "codebuddy",
    },
    "codex": {
        "rules_dir":    ".codex/rules",
        "skills_dir":   ".codex/skills",
        "commands_dir": ".codex/commands",
        "root_file":    "AGENTS.md",
        "rule_ext":     ".md",
        "skill_ext":    ".md",
        "cmd_ext":      ".md",
        "rule_fmt":     "codex",
        "cmd_fmt":      "codex",
    },
    "kiro": {
        "rules_dir":    ".kiro/steering",
        "skills_dir":   ".kiro/skills",
        "commands_dir": ".kiro/agents",
        "root_file":    "AGENTS.md",
        "rule_ext":     ".md",
        "skill_ext":    ".md",
        "cmd_ext":      ".md",
        "rule_fmt":     "kiro",
        "cmd_fmt":      "kiro",
    },
}

GITIGNORE = """# === AI Agent 配置（自动生成）===
.claude/rules/  .claude/skills/  .claude/commands/
.trae/rules/   .trae/skills/   .trae/commands/
.cursor/rules/ .cursor/skills/  .cursor/commands/
.codebuddy/rules/ .codebuddy/skills/ .codebuddy/commands/
.codex/rules/  .codex/skills/  .codex/commands/
.kiro/steering/ .kiro/skills/  .kiro/agents/
CLAUDE.md  AGENTS.md  CODEBUDDY.md

!.claude/settings.json  !.claude/output-styles/  !.claude/agents/
"""

# ============================================================================
# 解析 & 转换
# ============================================================================

def parse_fm(content):
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)', content, re.DOTALL)
    if not m: return {}, content
    try: meta = yaml.safe_load(m.group(1)) or {}
    except: meta = {}
    return meta, m.group(2).strip()

def fmt_yaml(d): return f"---\n{yaml.dump(d, allow_unicode=True, default_flow_style=False)}---\n"

# ---- 规则转换 ----
def rule_claude(meta, body):
    fm = {}
    if meta.get("paths"): fm["paths"] = meta["paths"]
    elif meta.get("globs"): fm["paths"] = meta["globs"]
    return (fmt_yaml(fm) + "\n" + body) if fm else body

def rule_trae(meta, body):
    fm = {"alwaysApply": bool(meta.get("always_apply"))}
    fm["globs"] = meta.get("globs") or meta.get("paths", [])
    if meta.get("description"): fm["description"] = meta["description"]
    return fmt_yaml(fm) + "\n" + body

def rule_cursor(meta, body):
    fm = {"alwaysApply": bool(meta.get("always_apply"))}
    globs = meta.get("globs") or meta.get("paths", [])
    fm["globs"] = ", ".join(globs) if isinstance(globs, list) else str(globs)
    if meta.get("description"): fm["description"] = meta["description"]
    return fmt_yaml(fm) + "\n" + body

def rule_codebuddy(meta, body):
    fm = {"enabled": True, "alwaysApply": bool(meta.get("always_apply"))}
    if meta.get("description"): fm["description"] = meta["description"]
    return fmt_yaml(fm) + "\n" + body

def rule_plain(meta, body):
    name = meta.get("name") or meta.get("id", "")
    if name and not body.startswith("#"): body = f"# {name}\n\n{body}"
    return body

RULE_FMTS = {"claude": rule_claude, "trae": rule_trae, "cursor": rule_cursor,
             "codebuddy": rule_codebuddy, "codex": rule_plain, "kiro": rule_plain}

# ---- 命令转换 ----
def cmd_claude(meta, body):
    fm = {}
    if meta.get("description"): fm["description"] = meta["description"]
    ah = meta.get("argument_hint") or meta.get("argument-hint","")
    if ah: fm["argument-hint"] = ah
    at = meta.get("allowed_tools") or meta.get("allowed-tools",[])
    if at: fm["allowed-tools"] = at
    if meta.get("model"): fm["model"] = meta["model"]
    return (fmt_yaml(fm) + "\n" + body) if fm else body

def cmd_trae(meta, body):
    fm = {}
    if meta.get("description"): fm["description"] = meta["description"]
    ah = meta.get("argument_hint") or meta.get("argument-hint","")
    if ah: fm["argument-hint"] = ah
    at = meta.get("allowed_tools") or meta.get("allowed-tools",[])
    if at: fm["allowed-tools"] = at
    return (fmt_yaml(fm) + "\n" + body) if fm else body

def cmd_plain(meta, body):
    name = meta.get("name") or meta.get("id", "")
    if name and not body.startswith("#"): body = f"# {name}\n\n{body}"
    return body

CMD_FMTS = {"claude": cmd_claude, "trae": cmd_trae, "cursor": cmd_plain,
            "codebuddy": cmd_plain, "codex": cmd_plain, "kiro": cmd_plain}

# ============================================================================
# 工具函数
# ============================================================================

def should_include(meta, target): return True if not meta.get("targets") else target in meta["targets"]

def wf(path, content, dry=False):
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    if dry: print(f"  [DRY] {path}"); return
    with open(path, "w", encoding="utf-8") as f: f.write(content)
    print(f"  [OK]  {path}")

# ============================================================================
# 初始化
# ============================================================================

def do_init(src):
    rd = os.path.join(src, "rules")
    sd = os.path.join(src, "skills")
    cd = os.path.join(src, "commands")
    for d in [src, rd, sd, cd]: os.makedirs(d, exist_ok=True); print(f"  [OK] 创建目录: {d}/")

    wf(os.path.join(src, "project.md"), """---
name: 项目名称
description: 项目简要描述
---
# 项目概述
## 技术栈
- 前端：React + TypeScript
- 后端：Node.js
## 常用命令
- 安装：`pnpm install`
- 开发：`pnpm dev`
- 测试：`pnpm test`
""")

    wf(os.path.join(rd, "coding-style.md"), """---
id: coding-style
name: 编码风格
description: 团队编码规范
always_apply: true
targets: [claude, trae, cursor, codebuddy, codex, kiro]
---
# 编码风格
## 命名
- 变量/函数：camelCase
- 常量：UPPER_SNAKE_CASE
- 类/接口：PascalCase
## 格式
- 2 空格缩进
- 单行 ≤ 120 字符
""")

    wf(os.path.join(cd, "review.md"), """---
name: review
description: 代码审查
argument_hint: <文件路径>
allowed_tools: [Read, Grep, Bash]
targets: [claude, trae, cursor, codebuddy, codex, kiro]
---
对 $ARGUMENTS 进行代码审查。
## 审查清单
1. 代码质量
2. 安全检查
3. 性能考量
4. 最佳实践
""")

    wf(os.path.join(cd, "commit.md"), """---
name: commit
description: 生成规范 Git 提交信息
allowed_tools: [Read, Bash, Grep]
targets: [claude, trae, cursor, codebuddy, codex, kiro]
---
分析当前暂存变更，生成 Conventional Commits 格式提交信息。
格式：`<type>(<scope>): <subject>`
""")

    wf(os.path.join(src, "sync-config.yaml"), """
targets:
  claude:    { enabled: true }
  trae:      { enabled: true }
  cursor:    { enabled: true }
  codebuddy: { enabled: true }
  codex:     { enabled: true }
  kiro:      { enabled: true }
""")
    print(f"\n✅ 初始化完成：{src}/")
    print(f"   运行：python agent-conventions.py --source {src}")

# ============================================================================
# 同步
# ============================================================================

def do_sync(src, dry=False, only_type=None, target_filter=None):
    rd = os.path.join(src, "rules")
    skd = os.path.join(src, "skills")
    cmd = os.path.join(src, "commands")
    pf = os.path.join(src, "project.md")
    cf = os.path.join(src, "sync-config.yaml")

    if not os.path.isdir(src):
        print(f"❌ 源目录 '{src}/' 不存在"); sys.exit(1)

    # 加载 sync-config.yaml
    if os.path.exists(cf):
        with open(cf, "r", encoding="utf-8") as f:
            c = yaml.safe_load(f) or {}
        for tn, tc in c.get("targets", {}).items():
            if tn in TARGETS: TARGETS[tn].update(tc)

    rule_files = sorted([f for f in os.listdir(rd) if f.endswith(".md")]) if os.path.isdir(rd) else []
    skill_dirs = sorted([d for d in os.listdir(skd) if os.path.isdir(os.path.join(skd, d))]) if os.path.isdir(skd) else []
    cmd_files  = sorted([f for f in os.listdir(cmd) if f.endswith(".md")]) if os.path.isdir(cmd) else []
    proj = open(pf, encoding="utf-8").read() if os.path.exists(pf) else ""

    do_r = only_type is None or only_type == "rules"
    do_s = only_type is None or only_type == "skills"
    do_c = only_type is None or only_type == "commands"

    print(f"\n📋 源: {src}/ | 规则:{len(rule_files)} 技能:{len(skill_dirs)} 命令:{len(cmd_files)}")
    if only_type: print(f"📋 模式: 仅 {only_type}")
    print()

    tgts = TARGETS
    if target_filter: tgts = {k: v for k, v in tgts.items() if k in target_filter}

    stats = {}
    for name, conf in tgts.items():
        if not conf.get("enabled", True): print(f"⏭️  [{name}] 跳过"); continue
        print(f"🔄 [{name.upper()}]")
        cnt = 0

        # ---- 规则 ----
        if do_r:
            rdir = conf["rules_dir"]; ext = conf["rule_ext"]; rfmt = conf["rule_fmt"]
            for rf in rule_files:
                src_c = open(os.path.join(rd, rf), encoding="utf-8").read()
                meta, _ = parse_fm(src_c)
                if not should_include(meta, name): continue
                out = RULE_FMTS[rfmt](meta, src_c)
                rid = meta.get("id", os.path.splitext(rf)[0])
                wf(os.path.join(rdir, f"{rid}{ext}"), out, dry); cnt += 1

        # ---- 技能 ----
        if do_s:
            sdir = conf["skills_dir"]
            for sd in skill_dirs:
                smd = os.path.join(skd, sd, "SKILL.md")
                if not os.path.exists(smd): continue
                td = os.path.join(sdir, sd)
                wf(os.path.join(td, "SKILL.md"), open(smd, encoding="utf-8").read(), dry); cnt += 1
                for extra in os.listdir(os.path.join(skd, sd)):
                    if extra == "SKILL.md": continue
                    ep = os.path.join(skd, sd, extra)
                    if os.path.isfile(ep):
                        wf(os.path.join(td, extra), open(ep, encoding="utf-8").read(), dry)

        # ---- 命令 ----
        if do_c:
            cdir = conf["commands_dir"]; cext = conf["cmd_ext"]; cfmt = conf["cmd_fmt"]
            for cf in cmd_files:
                src_c = open(os.path.join(cmd, cf), encoding="utf-8").read()
                meta, _ = parse_fm(src_c)
                if not should_include(meta, name): continue
                out = CMD_FMTS[cfmt](meta, src_c)
                cn = meta.get("name", os.path.splitext(cf)[0])
                wf(os.path.join(cdir, f"{cn}{cext}"), out, dry); cnt += 1

        # ---- 根级文件 ----
        if do_r:
            rfile = conf.get("root_file")
            if rfile and proj:
                _, pbody = parse_fm(proj)
                always = [(os.path.splitext(f)[0], open(os.path.join(rd,f),encoding="utf-8").read())
                          for f in rule_files if parse_fm(open(os.path.join(rd,f),encoding="utf-8").read())[0].get("always_apply")]
                body = pbody + "\n\n" + "\n\n".join(f"## {r[0]}\n\n{parse_fm(r[1])[1]}" for r in always)
                wf(rfile, body, dry); cnt += 1

        # .gitignore
        if not dry and not os.path.exists(".gitignore"):
            wf(".gitignore", GITIGNORE); cnt += 1
        elif not dry:
            with open(".gitignore", encoding="utf-8") as f:
                if src not in f.read():
                    with open(".gitignore", "a", encoding="utf-8") as f:
                        f.write(f"\n# AI Agent conventions source\n{src}/\n")

        stats[name] = cnt
        print(f"   ✅ {cnt} 个文件\n")

    print("="*50)
    print("📊 同步摘要")
    for n, c in stats.items(): print(f"   {n.upper():12s} → {c} 个文件")
    print("="*50)
    if not dry: print(f"\n💡 源文件：{src}/（纳入版本控制）\n   生成文件：各 .xxx/ 目录（已在 .gitignore 中排除）")

# ============================================================================
# 验证
# ============================================================================

def do_verify(src):
    print("🔍 验证\n")
    rd = os.path.join(src, "rules")
    if not os.path.isdir(src): print(f"❌ 源目录 '{src}/' 不存在"); return False
    rfs = sorted([f for f in os.listdir(rd) if f.endswith(".md")]) if os.path.isdir(rd) else []
    errors = []
    for rf in rfs:
        with open(os.path.join(rd, rf), encoding="utf-8") as f:
            meta, body = parse_fm(f.read())
        if not meta.get("id"): errors.append(f"{rf}: 缺少 id")
        if not meta.get("description"): errors.append(f"{rf}: 缺少 description")
        if not body.strip(): errors.append(f"{rf}: 正文为空")
    if errors:
        print(f"❌ {len(errors)} 个问题:"); [print(f"  • {e}") for e in errors]
        return False
    print(f"✅ {len(rfs)} 个源文件验证通过"); return True

# ============================================================================
# 入口
# ============================================================================

def main():
    p = argparse.ArgumentParser(description="多 AI 智能体 Rules & Skills & Commands 统一同步")
    p.add_argument("--source", default="_rules-source", help="源目录（默认: _rules-source）")
    p.add_argument("--init", action="store_true", help="初始化模板")
    p.add_argument("--verify", action="store_true", help="验证源文件")
    p.add_argument("--dry-run", action="store_true", help="预览模式")
    p.add_argument("--targets", type=str, help="目标逗号分隔: claude,trae,cursor,codebuddy,codex,kiro")
    p.add_argument("--only", choices=["rules","skills","commands"], help="只同步指定类型")
    a = p.parse_args()

    if a.init:              do_init(a.source)
    elif a.verify:          do_verify(a.source)
    else:
        tl = [t.strip() for t in a.targets.split(",")] if a.targets else None
        do_sync(a.source, dry=a.dry_run, only_type=a.only, target_filter=tl)

if __name__ == "__main__":
    main()