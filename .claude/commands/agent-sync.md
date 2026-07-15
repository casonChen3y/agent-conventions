---
description: 同步项目规范到 6 个 AI 编程助手（Claude Code / TRAE / Cursor / CodeBuddy / Codex / Kiro）
argument-hint: "[--init|--verify|--dry-run|--only rules|skills|commands|--source <dir>]"
allowed-tools:
  - Bash
  - Read
  - Write
  - Grep
  - Glob
---

将项目规范从源目录同步到六个 AI 编程助手的配置目录。**六个智能体全部同步 rules、skills、commands 三类内容。**

## 六个平台同步表

| 平台 | 规则目录 | 技能目录 | 命令目录 | 根文件 |
|------|---------|---------|---------|--------|
| Claude Code | `.claude/rules/` | `.claude/skills/` | `.claude/commands/` | `CLAUDE.md` |
| TRAE | `.trae/rules/` | `.trae/skills/` | `.trae/commands/` | — |
| Cursor | `.cursor/rules/` | `.cursor/skills/` | `.cursor/commands/` | — |
| CodeBuddy | `.codebuddy/rules/` | `.codebuddy/skills/` | `.codebuddy/commands/` | `CODEBUDDY.md` |
| Codex | `.codex/rules/` | `.codex/skills/` | `.codex/commands/` | `AGENTS.md` |
| Kiro | `.kiro/steering/` | `.kiro/skills/` | `.kiro/agents/` | `AGENTS.md` |

## 执行步骤

### Step 1：确认 agent-conventions.py 存在

```bash
ls agent-conventions.py
```

- **如果不存在**：创建文件（将下方 Python 脚本写入）
- 如果存在：继续

### Step 2：解析参数并执行

从 `$ARGUMENTS` 提取参数：

| 参数 | 效果 |
|------|------|
| 空 | 同步所有 6 平台 × 3 类型 |
| `--init` | 初始化源目录模板 |
| `--verify` | 验证源文件格式 |
| `--dry-run` | 预览不写入 |
| `--only rules` | 只同步规则 |
| `--only skills` | 只同步技能 |
| `--only commands` | 只同步命令 |
| `--source ./my-specs` | 指定源目录 |
| `claude,trae` | 只同步到指定平台 |

```bash
# 示例
python agent-conventions.py                    # 全部同步
python agent-conventions.py --only rules       # 只同步规则
python agent-conventions.py --targets claude,trae,cursor  # 只同步 3 个平台
python agent-conventions.py --init             # 初始化模板
```

### Step 3：显示同步结果

```bash
echo "=== 同步结果 ==="
for d in ".claude" ".trae" ".cursor" ".codebuddy" ".codex" ".kiro"; do
  name=$(echo $d | sed 's/^.//')
  rules=$(find $d -path "*/rules/*" -name "*.md" -o -name "*.mdc" 2>/dev/null | wc -l)
  skills=$(find $d -path "*/skills/*" -name "SKILL.md" 2>/dev/null | wc -l)
  cmds=$(find $d -path "*/commands/*" -o -path "*/agents/*" 2>/dev/null | grep -v skills | wc -l)
  echo "$name: $rules 规则 + $skills 技能 + $cmds 命令"
done
for f in CLAUDE.md AGENTS.md CODEBUDDY.md; do
  [ -f "$f" ] && echo "根文件: $f"
done
```

## agent-conventions.py 脚本

如果脚本不存在，创建以下内容：

```python
#!/usr/bin/env python3
"""agent-conventions.py — 多 AI 智能体 Rules & Skills & Commands 统一同步"""

import os, sys, re, yaml, argparse

# 六个智能体全量配置：每个都有 rules_dir / skills_dir / commands_dir / root_file
TARGETS = {
    "claude":    {"rules_dir":".claude/rules","skills_dir":".claude/skills","commands_dir":".claude/commands","root_file":"CLAUDE.md","rule_ext":".md","skill_ext":".md","cmd_ext":".md","rule_fmt":"claude","cmd_fmt":"claude"},
    "trae":      {"rules_dir":".trae/rules","skills_dir":".trae/skills","commands_dir":".trae/commands","root_file":None,"rule_ext":".md","skill_ext":".md","cmd_ext":".md","rule_fmt":"trae","cmd_fmt":"trae"},
    "cursor":    {"rules_dir":".cursor/rules","skills_dir":".cursor/skills","commands_dir":".cursor/commands","root_file":None,"rule_ext":".mdc","skill_ext":".md","cmd_ext":".md","rule_fmt":"cursor","cmd_fmt":"cursor"},
    "codebuddy": {"rules_dir":".codebuddy/rules","skills_dir":".codebuddy/skills","commands_dir":".codebuddy/commands","root_file":"CODEBUDDY.md","rule_ext":".md","skill_ext":".md","cmd_ext":".md","rule_fmt":"codebuddy","cmd_fmt":"codebuddy"},
    "codex":     {"rules_dir":".codex/rules","skills_dir":".codex/skills","commands_dir":".codex/commands","root_file":"AGENTS.md","rule_ext":".md","skill_ext":".md","cmd_ext":".md","rule_fmt":"codex","cmd_fmt":"codex"},
    "kiro":      {"rules_dir":".kiro/steering","skills_dir":".kiro/skills","commands_dir":".kiro/agents","root_file":"AGENTS.md","rule_ext":".md","skill_ext":".md","cmd_ext":".md","rule_fmt":"kiro","cmd_fmt":"kiro"},
}

GITIGNORE = ".claude/ .trae/ .cursor/ .codebuddy/ .codex/ .kiro/\nCLAUDE.md AGENTS.md CODEBUDDY.md\n"

def parse_fm(content):
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)', content, re.DOTALL)
    if not m: return {}, content
    try: meta = yaml.safe_load(m.group(1)) or {}
    except: meta = {}
    return meta, m.group(2).strip()

def fmt_yaml(d): return f"---\n{yaml.dump(d, allow_unicode=True, default_flow_style=False)}---\n"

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

RULE_FMTS = {"claude": rule_claude, "trae": rule_trae, "cursor": rule_cursor, "codebuddy": rule_codebuddy, "codex": rule_plain, "kiro": rule_plain}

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

CMD_FMTS = {"claude": cmd_claude, "trae": cmd_trae, "cursor": cmd_plain, "codebuddy": cmd_plain, "codex": cmd_plain, "kiro": cmd_plain}

def should_include(meta, target): return True if not meta.get("targets") else target in meta["targets"]

def wf(path, content, dry=False):
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    if dry: print(f"  [DRY] {path}"); return
    with open(path, "w", encoding="utf-8") as f: f.write(content)
    print(f"  [OK]  {path}")

def do_init(src):
    rd = os.path.join(src, "rules"); sd = os.path.join(src, "skills"); cd = os.path.join(src, "commands")
    for d in [src, rd, sd, cd]: os.makedirs(d, exist_ok=True); print(f"  [OK] 创建目录: {d}/")
    wf(os.path.join(src, "project.md"),"""---\nname: 项目名称\ndescription: 项目简要描述\n---\n# 项目概述\n## 技术栈\n- 前端：React + TypeScript\n- 后端：Node.js\n## 常用命令\n- 安装：`pnpm install`\n- 开发：`pnpm dev`\n- 测试：`pnpm test`\n""")
    wf(os.path.join(rd, "coding-style.md"),"""---\nid: coding-style\nname: 编码风格\ndescription: 团队编码规范\nalways_apply: true\ntargets: [claude, trae, cursor, codebuddy, codex, kiro]\n---\n# 编码风格\n## 命名\n- 变量/函数：camelCase\n- 常量：UPPER_SNAKE_CASE\n- 类/接口：PascalCase\n## 格式\n- 2 空格缩进\n- 单行 ≤ 120 字符\n""")
    wf(os.path.join(cd, "review.md"),"""---\nname: review\ndescription: 代码审查\nargument_hint: <文件路径>\nallowed_tools: [Read, Grep, Bash]\ntargets: [claude, trae, cursor, codebuddy, codex, kiro]\n---\n对 $ARGUMENTS 进行代码审查。\n## 审查清单\n1. 代码质量\n2. 安全检查\n3. 性能考量\n4. 最佳实践\n""")
    wf(os.path.join(cd, "commit.md"),"""---\nname: commit\ndescription: 生成规范 Git 提交信息\nallowed_tools: [Read, Bash, Grep]\ntargets: [claude, trae, cursor, codebuddy, codex, kiro]\n---\n分析当前暂存变更，生成 Conventional Commits 格式提交信息。\n格式：`<type>(<scope>): <subject>`\n""")
    print(f"\n✅ 初始化完成：{src}/")

def do_sync(src="./ai-agent-config", dry=False, only_type=None, target_filter=None):
    # 1. 路径初始化
    rd = os.path.join(src, "rules")
    skd = os.path.join(src, "skills")
    cmd_dir = os.path.join(src, "commands")  # 重命名为 cmd_dir 避免与配置文件 cf 冲突
    pf = os.path.join(src, "project.md")
    config_file = os.path.join(src, "sync-config.yaml")  # 重命名为 config_file 避免与循环变量冲突

    # 2. 校验源目录
    if not os.path.isdir(src):
        print(f"❌ 源目录 '{src}/' 不存在")
        sys.exit(1)

    # 3. 加载外部配置
    if os.path.exists(config_file):
        with open(config_file, "r", encoding="utf-8") as f:
            c = yaml.safe_load(f) or {}
        for tn, tc in c.get("targets", {}).items():
            if tn in TARGETS:
                TARGETS[tn].update(tc)

    # 4. 扫描源文件列表
    rule_files = sorted([f for f in os.listdir(rd) if f.endswith(".md")]) if os.path.isdir(rd) else []
    skill_dirs = sorted([d for d in os.listdir(skd) if os.path.isdir(os.path.join(skd, d))]) if os.path.isdir(skd) else []
    cmd_files = sorted([f for f in os.listdir(cmd_dir) if f.endswith(".md")]) if os.path.isdir(cmd_dir) else []

    # 5. 读取项目级根文件 (修复了Tab缩进，并优化了读取逻辑)
    proj = ""
    if os.path.exists(pf):
        with open(pf, encoding="utf-8") as f:
            proj = f.read()
    elif os.path.exists('./CLAUDE.md'):
        with open('./CLAUDE.md', encoding="utf-8") as f:
            proj = f.read()

    # 6. 确定同步范围
    do_r = only_type is None or only_type == "rules"
    do_s = only_type is None or only_type == "skills"
    do_c = only_type is None or only_type == "commands"

    print(f"\n📋 源: {src}/ | 规则:{len(rule_files)} 技能:{len(skill_dirs)} 命令:{len(cmd_files)}")
    if only_type:
        print(f"📋 模式: 仅 {only_type}")
    print()

    # 7. 过滤目标工具
    tgts = TARGETS
    if target_filter:
        tgts = {k: v for k, v in tgts.items() if k in target_filter}

    stats = {}
    for name, conf in tgts.items():
        if not conf.get("enabled", True):
            print(f"⏭️  [{name}] 跳过")
            continue

        print(f"🔄 [{name.upper()}]")
        cnt = 0

        # 处理规则
        if do_r:
            rdir = conf["rules_dir"]
            ext = conf["rule_ext"]
            rfmt = conf["rule_fmt"]
            for rf in rule_files:
                with open(os.path.join(rd, rf), encoding="utf-8") as f:
                    src_c = f.read()
                meta, _ = parse_fm(src_c)
                if not should_include(meta, name):
                    continue
                out = RULE_FMTS[rfmt](meta, src_c)
                rid = meta.get("id", os.path.splitext(rf)[0])
                wf(os.path.join(rdir, f"{rid}{ext}"), out, dry)
                cnt += 1

        # 处理技能
        if do_s:
            sdir = conf["skills_dir"]
            for sd in skill_dirs:
                smd = os.path.join(skd, sd, "SKILL.md")
                if not os.path.exists(smd):
                    continue
                td = os.path.join(sdir, sd)
                with open(smd, encoding="utf-8") as f:
                    wf(os.path.join(td, "SKILL.md"), f.read(), dry)
                
                # 复制技能目录下的其他附属文件
                for extra in os.listdir(os.path.join(skd, sd)):
                    extra_path = os.path.join(skd, sd, extra)
                    if extra != "SKILL.md" and os.path.isfile(extra_path):
                        with open(extra_path, encoding="utf-8") as f:
                            wf(os.path.join(td, extra), f.read(), dry)
                cnt += 1

        # 处理命令
        if do_c:
            cdir = conf["commands_dir"]
            cext = conf["cmd_ext"]
            cfmt = conf["cmd_fmt"]
            for cmd_file in cmd_files:  # 使用 cmd_file 替代 cf 避免变量名冲突
                with open(os.path.join(cmd_dir, cmd_file), encoding="utf-8") as f:
                    src_c = f.read()
                meta, _ = parse_fm(src_c)
                if not should_include(meta, name):
                    continue
                out = CMD_FMTS[cfmt](meta, src_c)
                cn = meta.get("name", os.path.splitext(cmd_file)[0])
                wf(os.path.join(cdir, f"{cn}{cext}"), out, dry)
                cnt += 1

        # 处理根文件聚合
        if do_r:
            rfile = conf.get("root_file")
            if rfile and proj:
                _, pbody = parse_fm(proj)
                always_contents = []
                for f_name in rule_files:
                    with open(os.path.join(rd, f_name), encoding="utf-8") as f:
                        content = f.read()
                    meta, body = parse_fm(content)
                    if meta.get("always_apply"):
                        always_contents.append((os.path.splitext(f_name)[0], body))
                
                body = pbody + "\n\n" + "\n\n".join(f"## {r[0]}\n\n{r[1]}" for r in always_contents)
                wf(rfile, body, dry)
                cnt += 1

        # 自动维护 .gitignore
        if not dry and not os.path.exists(".gitignore"):
            wf(".gitignore", GITIGNORE, dry)
            cnt += 1

        stats[name] = cnt
        print(f"   ✅ {cnt} 个文件\n")

    # 8. 打印同步摘要
    print("=" * 50 + "\n📊 同步摘要")
    for n, c in stats.items():
        print(f"   {n.upper():12s} → {c} 个文件")
    print("=" * 50)
    if not dry:
        print(f"\n💡 源文件：{src}/（纳入版本控制）")

def do_verify(src):
    print("🔍 验证\n"); rd = os.path.join(src, "rules")
    if not os.path.isdir(src): print(f"❌ 源目录 '{src}/' 不存在"); return False
    rfs = sorted([f for f in os.listdir(rd) if f.endswith(".md")]) if os.path.isdir(rd) else []
    errors = []
    for rf in rfs:
        with open(os.path.join(rd, rf), encoding="utf-8") as f:
            meta, body = parse_fm(f.read())
        if not meta.get("id"): errors.append(f"{rf}: 缺少 id")
        if not meta.get("description"): errors.append(f"{rf}: 缺少 description")
        if not body.strip(): errors.append(f"{rf}: 正文为空")
    if errors: print(f"❌ {len(errors)} 个问题:"); [print(f"  • {e}") for e in errors]; return False
    print(f"✅ {len(rfs)} 个源文件验证通过"); return True

def main():
    p = argparse.ArgumentParser(description="多 AI 智能体 Rules & Skills & Commands 统一同步")
    p.add_argument("--source", default="_rules-source", help="源目录（默认: _rules-source）")
    p.add_argument("--init", action="store_true", help="初始化模板")
    p.add_argument("--verify", action="store_true", help="验证源文件")
    p.add_argument("--dry-run", action="store_true", help="预览模式")
    p.add_argument("--targets", type=str, help="目标逗号分隔")
    p.add_argument("--only", choices=["rules","skills","commands"], help="只同步指定类型")
    a = p.parse_args()
    if a.init: do_init(a.source)
    elif a.verify: do_verify(a.source)
    else:
        tl = [t.strip() for t in a.targets.split(",")] if a.targets else None
        do_sync(a.source, dry=a.dry_run, only_type=a.only, target_filter=tl)

if __name__ == "__main__":
    main()
```

## 注意事项

- 六个智能体全部获得 rules、skills、commands 三类文件，统一在各自配置目录下
- 即使某平台不原生支持某个概念（如 Cursor 无 commands 系统），文件仍会生成供参考使用
- 源目录 `_rules-source/`（可自定义）是唯一真相源
- 生成的文件通过 `.gitignore` 排除，请勿手动编辑