---
description: 同步项目规范、技能skills、指令commands到 6 个 AI 编程助手（Claude Code / TRAE / Cursor / CodeBuddy / Codex / Kiro）
argument-hint: "[--init|--verify|--dry-run|--only rules|skills|commands|--source <dir>|--targets claude,trae]"
allowed-tools:
  - Bash
  - Read
  - Write
  - Grep
  - Glob
---

将项目项目规范、技能skills、指令commands从源目录同步到六个 AI 编程助手的配置目录。**六个智能体全部同步 rules、skills、commands 三类内容。**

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
| 空 | 同步所有 6 平台 x 3 类型 |
| `--init` | 初始化源目录模板 |
| `--verify` | 验证源文件格式 |
| `--dry-run` | 预览不写入 |
| `--only rules` | 只同步规则 |
| `--only skills` | 只同步技能 |
| `--only commands` | 只同步命令 |
| `--source ./my-specs` | 指定源目录 |
| `--targets claude,trae` | 只同步到指定平台 |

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
  # Kiro 规则目录为 steering/ 而非 rules/，需额外统计
  [ "$d" = ".kiro" ] && rules=$(find $d -path "*/steering/*" -name "*.md" 2>/dev/null | wc -l)
  skills=$(find $d -path "*/skills/*" -name "SKILL.md" 2>/dev/null | wc -l)
  cmds=$(find $d -path "*/commands/*" -o -path "*/agents/*" 2>/dev/null | grep -v skills | wc -l)
  echo "$name: $rules 规则 + $skills 技能 + $cmds 命令"
done
echo "--- 项目规范文件（硬连接检测） ---"
for f in CLAUDE.md AGENTS.md CODEBUDDY.md; do
  if [ -f "$f" ]; then
    # 硬连接检测：比较 inode 与源文件是否一致
    if [ -f "./project.md" ] && [ "$(stat -c '%i' "$f" 2>/dev/null || echo 0)" = "$(stat -c '%i' "./project.md" 2>/dev/null || echo 1)" ]; then
      echo "  $f -> ./project.md (hardlink)"
    else
      echo "  $f (普通文件)"
    fi
  fi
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

# 默认值：源文件未指定时 always_apply 默认 false（按需加载），globs/paths 默认全部文件
# 源文件无 frontmatter 时，parse_fm 返回空 meta，走默认值 → 按需加载
DEFAULT_ALWAYS_APPLY = False
DEFAULT_GLOBS = ["**/*"]

def parse_fm(content):
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)', content, re.DOTALL)
    if not m: return {}, content
    try: meta = yaml.safe_load(m.group(1)) or {}
    except: meta = {}
    return meta, m.group(2).strip()

def fmt_yaml(d): return f"---\n{yaml.dump(d, allow_unicode=True, default_flow_style=False)}---\n"

# ---- 规则格式转换函数 ----
# 所有函数均接收 (meta, body)，body 为去除 frontmatter 后的纯正文
# 未指定 always_apply 时默认 false（按需加载），未指定 paths/globs 时默认全部文件
# 源文件无 frontmatter（meta 为空）→ 各平台均生成按需加载规则

def rule_claude(meta, body):
    """Claude 无 alwaysApply 概念：通过 paths 控制加载范围。
       always_apply=true 时不设置 paths（全局生效），否则设置 paths 限定范围。"""
    if meta.get("always_apply"):
        # 全局生效：Claude 不设置 paths 即默认全部场景
        return body
    fm = {"paths": meta.get("paths") or meta.get("globs") or DEFAULT_GLOBS}
    return fmt_yaml(fm) + "\n" + body

def rule_trae(meta, body):
    fm = {"alwaysApply": meta.get("always_apply", DEFAULT_ALWAYS_APPLY)}
    fm["globs"] = meta.get("globs") or meta.get("paths") or DEFAULT_GLOBS
    if meta.get("description"): fm["description"] = meta["description"]
    return fmt_yaml(fm) + "\n" + body

def rule_cursor(meta, body):
    fm = {"alwaysApply": meta.get("always_apply", DEFAULT_ALWAYS_APPLY)}
    globs = meta.get("globs") or meta.get("paths") or DEFAULT_GLOBS
    fm["globs"] = ", ".join(globs) if isinstance(globs, list) else str(globs)
    if meta.get("description"): fm["description"] = meta["description"]
    return fmt_yaml(fm) + "\n" + body

def rule_codebuddy(meta, body):
    fm = {"enabled": True, "alwaysApply": meta.get("always_apply", DEFAULT_ALWAYS_APPLY)}
    fm["globs"] = meta.get("globs") or meta.get("paths") or DEFAULT_GLOBS
    if meta.get("description"): fm["description"] = meta["description"]
    return fmt_yaml(fm) + "\n" + body

def rule_plain(meta, body):
    """codex / kiro 使用纯文本格式，无 frontmatter。按需加载由智能体自行判断。"""
    name = meta.get("name") or meta.get("id", "")
    if name and not body.startswith("#"): body = f"# {name}\n\n{body}"
    return body

RULE_FMTS = {"claude": rule_claude, "trae": rule_trae, "cursor": rule_cursor, "codebuddy": rule_codebuddy, "codex": rule_plain, "kiro": rule_plain}

# ---- 命令格式转换函数 ----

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

def hardlink_file(src_abs, dst, dry=False):
    """创建硬连接 dst -> src_abs。Windows/Linux/macOS 均无需管理员权限。
       硬连接让两个路径指向同一份磁盘数据，修改任一文件即同步所有连接。"""
    if dry:
        print(f"  [DRY] hardlink {dst} -> {src_abs}")
        return
    # 移除已有文件或旧连接
    if os.path.exists(dst):
        os.unlink(dst)
    try:
        os.link(src_abs, dst)
        print(f"  [LINK] {dst} -> {src_abs}")
    except OSError as e:
        # 降级（跨卷 / 文件系统不支持硬连接）：复制文件
        with open(src_abs, encoding="utf-8") as f:
            content = f.read()
        with open(dst, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"  [COPY] {dst} (hardlink failed: {e})")

def do_init(src):
    rd = os.path.join(src, "rules"); sd = os.path.join(src, "skills"); cd = os.path.join(src, "commands")
    for d in [src, rd, sd, cd]: os.makedirs(d, exist_ok=True); print(f"  [OK] 创建目录: {d}/")
    wf(os.path.join(src, "project.md"),"""---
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
    wf(os.path.join(rd, "coding-style.md"),"""---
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
- 单行 <= 120 字符
""")
    wf(os.path.join(rd, "api-design.md"),"""---
id: api-design
name: API 设计规范
description: RESTful API 设计规范，按需加载
# 注意：不指定 always_apply 时默认为 false，即按需加载
# 不指定 paths/globs 时默认匹配所有文件
---
# API 设计规范
## URL 命名
- 使用复数名词：/users, /orders
- 层级不超过 3 层
## 响应格式
- 统一使用 { code, data, message } 结构
""")
    wf(os.path.join(cd, "review.md"),"""---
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
    wf(os.path.join(cd, "commit.md"),"""---
name: commit
description: 生成规范 Git 提交信息
allowed_tools: [Read, Bash, Grep]
targets: [claude, trae, cursor, codebuddy, codex, kiro]
---
分析当前暂存变更，生成 Conventional Commits 格式提交信息。
格式：`<type>(<scope>): <subject>`
""")
    print(f"\n[OK] 初始化完成: {src}/")

def do_sync(src="./docs/commons", dry=False, only_type=None, target_filter=None):
    if src is None:
        src = "./docs/commons"
    # 1. 路径初始化
    rd = os.path.join(src, "rules")
    skd = os.path.join(src, "skills")
    cmd_dir = os.path.join(src, "commands")
    pf = os.path.join("./project.md")
    config_file = os.path.join(src, "sync-config.yaml")

    # 2. 校验源目录
    if not os.path.isdir(src):
        print(f"[ERROR] 源目录 '{src}/' 不存在")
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

    # 5. 校验项目规范源文件是否存在（用于后续创建硬连接）
    if not os.path.exists(pf):
        # 如果源 project.md 不存在但根目录已有 CLAUDE.md，尝试将其作为源
        if os.path.exists('./CLAUDE.md') and not os.path.islink('./CLAUDE.md'):
            print(f"[INFO] project.md 不存在，将 CLAUDE.md 作为源文件")
			with open('./CLAUDE.md', encoding="utf-8") as f:
                content = f.read()
            wf(pf, content)
        else:
            print(f"[WARN] 源 project.md 不存在: {pf}")

    # 6. 确定同步范围
    do_r = only_type is None or only_type == "rules"
    do_s = only_type is None or only_type == "skills"
    do_c = only_type is None or only_type == "commands"

    print(f"\n[INFO] 源: {src}/ | 规则:{len(rule_files)} 技能:{len(skill_dirs)} 命令:{len(cmd_files)}")
    if only_type:
        print(f"[INFO] 模式: 仅 {only_type}")
    print()

    # 7. 过滤目标工具
    tgts = TARGETS
    if target_filter:
        tgts = {k: v for k, v in tgts.items() if k in target_filter}

    stats = {}
    root_files = set()  # 收集所有需要创建硬连接的根文件（去重，如 AGENTS.md 由 codex 和 kiro 共享）

    for name, conf in tgts.items():
        if not conf.get("enabled", True):
            print(f"[SKIP] [{name}] 跳过")
            continue

        print(f"[SYNC] [{name.upper()}]")
        cnt = 0

        # 处理规则
        if do_r:
            rdir = conf["rules_dir"]
            ext = conf["rule_ext"]
            rfmt = conf["rule_fmt"]
            for rf in rule_files:
                with open(os.path.join(rd, rf), encoding="utf-8") as f:
                    src_c = f.read()
                meta, body = parse_fm(src_c)
                if not should_include(meta, name):
                    continue
                out = RULE_FMTS[rfmt](meta, body)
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
            for cmd_file in cmd_files:
                with open(os.path.join(cmd_dir, cmd_file), encoding="utf-8") as f:
                    src_c = f.read()
                meta, body = parse_fm(src_c)
                if not should_include(meta, name):
                    continue
                out = CMD_FMTS[cfmt](meta, body)
                cn = meta.get("name", os.path.splitext(cmd_file)[0])
                wf(os.path.join(cdir, f"{cn}{cext}"), out, dry)
                cnt += 1

        # 收集根文件名（稍后统一创建硬连接）
        if do_r and conf.get("root_file"):
            root_files.add(conf["root_file"])

        stats[name] = cnt
        print(f"   [OK] {cnt} 个文件\n")

    # 8. 创建项目规范根文件的硬连接（所有平台共享同一源文件）
    if do_r and root_files and os.path.exists(pf):
        project_abs = os.path.abspath(pf)
        print(f"[LINK] 创建项目规范文件硬连接 -> {pf}")
        for root_file in sorted(root_files):
            hardlink_file(project_abs, root_file, dry)
    
        # 额外处理 CLAUDE.md 硬链接
        claude_md = "./CLAUDE.md"
        if os.path.exists(claude_md):
            print(f"[LINK] 创建 CLAUDE.md 硬连接 -> {pf}")
            hardlink_file(project_abs, claude_md, dry)
        else:
            print(f"[INFO] {claude_md} 不存在，跳过 CLAUDE.md 连接")
    elif do_r and root_files:
        print(f"[WARN] 源 project.md 不存在: {pf}，跳过根文件连接")

    # 9. 自动维护 .gitignore：存在则合并缺失条目，不存在则创建
    if not dry:
        existing_lines = []
        if os.path.exists(".gitignore"):
            with open(".gitignore", encoding="utf-8") as f:
                existing_lines = [line.rstrip("\n") for line in f.readlines()]
        # 解析 GITIGNORE 中的条目（支持空格分隔和换行分隔）
        needed = [e.strip() for e in GITIGNORE.replace("\n", " ").split() if e.strip()]
        merged = list(existing_lines)
        for entry in needed:
            if entry not in merged:
                merged.append(entry)
        if merged != existing_lines:
            with open(".gitignore", "w", encoding="utf-8") as f:
                f.write("\n".join(merged) + "\n")
            print(f"  [OK]  .gitignore ({'updated' if existing_lines else 'created'})")

    # 10. 打印同步摘要
    print("=" * 50 + "\n[SUMMARY] 同步摘要")
    for n, c in stats.items():
        print(f"   {n.upper():12s} -> {c} 个文件")
    if root_files and os.path.exists(pf):
        print(f"   {'(hardlinks)':12s} -> {len(root_files)} 个连接 ({', '.join(sorted(root_files))})")
    print("=" * 50)
    if not dry:
        print(f"\n[INFO] 源文件: {src}/ (纳入版本控制)")
        if root_files:
            print(f"[INFO] 项目规范采用硬连接方式，修改任一连接文件即同步到所有智能体")

def do_verify(src):
    print("[VERIFY] 验证\n"); rd = os.path.join(src, "rules")
    if not os.path.isdir(src): print(f"[ERROR] 源目录 '{src}/' 不存在"); return False
    rfs = sorted([f for f in os.listdir(rd) if f.endswith(".md")]) if os.path.isdir(rd) else []
    errors = []
    for rf in rfs:
        with open(os.path.join(rd, rf), encoding="utf-8") as f:
            meta, body = parse_fm(f.read())
        if not meta.get("id"): errors.append(f"{rf}: 缺少 id")
        if not meta.get("description"): errors.append(f"{rf}: 缺少 description")
        if not body.strip(): errors.append(f"{rf}: 正文为空")
    if errors: print(f"[ERROR] {len(errors)} 个问题:"); [print(f"  - {e}") for e in errors]; return False
    print(f"[OK] {len(rfs)} 个源文件验证通过"); return True

def main():
    p = argparse.ArgumentParser(description="多 AI 智能体 Rules & Skills & Commands 统一同步")
    p.add_argument("--source", help="源目录")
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
- 源目录 `_rules-source/`（可自定义）是唯一真相源，纳入版本控制
- 生成的文件通过 `.gitignore` 排除，请勿手动编辑

## 项目规范文件硬连接机制

项目级规范文件（CLAUDE.md / AGENTS.md / CODEBUDDY.md）采用**硬连接（hardlink）**方式，统一指向 `./project.md`：

```
./project.md          <-- 唯一真相源（纳入版本控制）
    ^~~~~~~~~~~~~^~~~~~~~~~~~~^
    |            |            |
CLAUDE.md    AGENTS.md    CODEBUDDY.md    <-- 硬连接（.gitignore 排除）
```

**工作原理：**
- 硬连接让两个路径指向磁盘上同一份数据，操作系统层面完全等价
- 修改任意一个连接文件（如 `CLAUDE.md`），实际修改的是同一份数据，所有路径立即可见
- 真正的实时双向同步，无需手动重新运行同步脚本

**跨平台兼容性：**
- Windows（NTFS）、Linux（ext4/xfs）、macOS（APFS/HFS+）均原生支持，无需管理员权限
- 唯一限制：源文件和连接文件必须在同一卷/分区上（项目内天然满足）
- 若文件系统不支持硬连接（如 exFAT），脚本自动降级为文件复制，并输出 `[COPY]` 警告

**推荐工作流：**
```bash
# 首次初始化
python agent-conventions.py --init        # 生成模板
python agent-conventions.py               # 同步 rules/skills/commands + 创建硬连接

# 日常使用：直接编辑任意根文件即可
vim CLAUDE.md                             # 修改项目规范，所有智能体即时生效
```

## 规则转换默认值说明

源文件无 frontmatter（纯 Markdown）或 frontmatter 中未指定以下字段时，转换函数使用默认值。**核心原则：默认按需加载，避免规则泛滥。**

| 字段 | 默认值 | 说明 |
|------|--------|------|
| `always_apply` | `false` | 规则默认不常驻，由智能体根据上下文决定是否加载 |
| `paths` / `globs` | `["**/*"]` | 规则默认匹配所有文件类型 |
| `description` | 无（可选） | 不强制要求 |

### 各平台按需加载机制

| 平台 | 实现方式 | 无 frontmatter 源文件转换结果 |
|------|---------|---------------------------|
| Claude Code | 设置 `paths` 限定范围；无 `paths` 时全局生效 | `paths: ["**/*"]`（按需，匹配所有文件） |
| TRAE | `alwaysApply: false` + `globs` | `alwaysApply: false` + `globs: ["**/*"]` |
| Cursor | `alwaysApply: false` + `globs` | `alwaysApply: false` + `globs: "**/*"` |
| CodeBuddy | `alwaysApply: false` + `globs` | `enabled: true` + `alwaysApply: false` + `globs: ["**/*"]` |
| Codex / Kiro | 纯文本（无 frontmatter），智能体自行判断 | 纯 Markdown（无元数据） |

### 两种典型场景

**场景 A：源文件无 frontmatter（纯 Markdown）**
```markdown
# 团队编码规范
- 使用 2 空格缩进
```
转换结果（TRAE 为例）：
```yaml
---
alwaysApply: false
globs:
- '**/*'
---
# 团队编码规范
- 使用 2 空格缩进
```

**场景 B：显式声明全局生效**
```yaml
---
always_apply: true
globs: ["src/**/*.ts"]
---
# 仅对 TS 文件生效的规范
```
转换结果：`alwaysApply: true` + `globs: ["src/**/*.ts"]`，始终生效且仅匹配 TS 文件。

如需限制规则作用范围，在源文件 frontmatter 中显式指定即可：
```yaml
always_apply: true
globs: ["src/**/*.ts", "src/**/*.tsx"]
```