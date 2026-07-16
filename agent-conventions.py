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
    """创建硬链接 dst -> src_abs。Windows/Linux/macOS 均无需管理员权限。
       硬链接让两个路径指向同一份磁盘数据，修改任一文件即同步所有连接。"""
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
        # 降级（跨卷 / 文件系统不支持硬链接）：复制文件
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
对代码进行代码审查。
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

    # 5. 校验项目规范源文件是否存在（用于后续创建硬链接）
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
    root_files = set()  # 收集所有需要创建硬链接的根文件（去重，如 AGENTS.md 由 codex 和 kiro 共享）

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

        # 收集根文件名（稍后统一创建硬链接）
        if do_r and conf.get("root_file"):
            root_files.add(conf["root_file"])

        stats[name] = cnt
        print(f"   [OK] {cnt} 个文件\n")

    # 8. 创建项目规范根文件的硬链接（所有平台共享同一源文件）
    if do_r and root_files and os.path.exists(pf):
        project_abs = os.path.abspath(pf)
        print(f"[LINK] 创建项目规范文件硬链接 -> {pf}")
        for root_file in sorted(root_files):
            hardlink_file(project_abs, root_file, dry)

        # 额外处理 CLAUDE.md 硬链接
        claude_md = "./CLAUDE.md"
        if os.path.exists(claude_md):
            print(f"[LINK] 创建 CLAUDE.md 硬链接 -> {pf}")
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
            print(f"[INFO] 项目规范采用硬链接方式，修改任一连接文件即同步到所有智能体")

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
