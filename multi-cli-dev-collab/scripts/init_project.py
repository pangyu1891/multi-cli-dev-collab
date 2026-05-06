#!/usr/bin/env python3
"""
多CLI协作项目Wiki初始化脚本

用法:
    python init_project.py --name "项目名" --roles "角色1,角色2,..." [选项]

功能:
    - 在 {output}/wiki/ 下创建完整目录结构
    - 从模板填充变量生成项目文档
    - 为每个角色生成角色上下文卡
    - 可选:执行 git init 并提交初始 wiki/
"""

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# Windows 控制台默认 GBK 编码,在输出 Unicode(如 ✓、•)时会报 UnicodeEncodeError。
# 强制 stdout/stderr 使用 UTF-8(Python 3.7+ 支持)。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


# ═══════════════════════════════════════════════════════════
# 常量定义
# ═══════════════════════════════════════════════════════════

# 角色名到CLI名的转换规则:去掉"工程师""师"等后缀,转为小写+连字符
ROLE_SUFFIXES = ["工程师", "师", "开发", "专员", "负责人", "专家"]

# 常见角色名到职责描述的映射(用于 agent.md.template 的 {RESPONSIBILITY} 变量)
DEFAULT_RESPONSIBILITIES = {
    "architect": "负责系统整体架构设计,包括技术选型、模块划分、接口定义、性能规划,以及关键技术的可行性验证和技术决策记录",
    "backend-dev": "负责后端API的设计与实现,包括业务逻辑开发、数据库模型设计、接口文档维护、单元测试编写和服务端性能优化",
    "frontend-dev": "负责前端页面开发、UI组件实现、用户交互逻辑、前后端联调、响应式适配和前端性能优化",
    "database-dev": "负责数据库设计与管理、数据迁移脚本编写、SQL性能优化、数据一致性保障和数据备份策略",
    "devops": "负责CI/CD流水线搭建、容器化部署配置、基础设施管理、监控告警配置和运维自动化",
    "mobile-dev": "负责移动端应用开发、原生功能集成、跨平台适配、App性能优化和发布流程管理",
    "test-dev": "负责测试策略制定、自动化测试框架搭建、测试用例编写、缺陷跟踪和质量保障流程",
    "product": "负责产品需求分析、功能规划、用户故事编写、原型设计和产品迭代计划",
    "ui-designer": "负责用户界面设计、交互设计、视觉规范制定、设计稿输出和设计系统维护",
    "fullstack-dev": "负责前后端全栈开发,包括API实现、页面开发、数据库设计和功能端到端交付",
    "default": "负责该角色对应的技术领域工作,按照项目规范完成分配的开发任务,参与技术讨论和代码评审",
}

# 主要模板文件列表(相对 assets 目录)
MAIN_TEMPLATES = ["project.md.template", "status.md.template", "workspace.md.template"]
AGENT_TEMPLATE = "agent.md.template"


def parse_args() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="初始化多CLI协作项目的wiki目录结构和文件",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s -n "在线商城" -r "架构师,后端工程师,前端工程师,运维工程师"
  %(prog)s -n "在线商城" -r "架构师,后端工程师,前端工程师" -d "面向中小企业的B2C电商系统" -t "React,Node.js,PostgreSQL"
  %(prog)s -n "在线商城" -r "后端工程师,前端工程师" -o ./my-project --git-init
        """,
    )
    parser.add_argument(
        "--name", "-n",
        required=True,
        help="项目名称(必填)",
    )
    parser.add_argument(
        "--roles", "-r",
        required=True,
        help='角色列表,逗号分隔,格式如 "架构师,后端工程师,前端工程师"(必填,最多4个)',
    )
    parser.add_argument(
        "--description", "-d",
        default="(待补充)",
        help="项目描述(可选,默认'(待补充)')",
    )
    parser.add_argument(
        "--tech-stack", "-t",
        default="(待补充)",
        help="技术栈(可选,默认'(待补充)')",
    )
    parser.add_argument(
        "--output", "-o",
        default=".",
        help="项目根目录(可选,默认当前目录),脚本会在其下创建 wiki/",
    )
    parser.add_argument(
        "--git-init",
        action="store_true",
        help="在项目根目录执行 git init 并提交初始 wiki/(可选,默认不执行)",
    )
    return parser.parse_args()


def role_to_cli_name(role: str) -> str:
    """
    将角色中文名转换为CLI标识名。

    规则:
        1. 去掉"工程师""师""开发""专员"等常见后缀
        2. 转为小写
        3. 中文字符之间用连字符连接
        4. 去掉首尾空白

    示例:
        "后端工程师"  → "backend-dev"
        "前端工程师"  → "frontend-dev"
        "架构师"      → "architect"
        "DevOps工程师" → "devops"
        "UI设计师"    → "ui-designer"
    """
    role = role.strip()

    # 去掉已知后缀
    for suffix in ROLE_SUFFIXES:
        if role.endswith(suffix):
            role = role[: -len(suffix)]
            break

    role = role.strip()

    # 常见角色名映射(中文→英文CLI名)
    common_mappings = {
        "架构": "architect",
        "架构师": "architect",
        "后端": "backend-dev",
        "前端": "frontend-dev",
        "数据库": "database-dev",
        "运维": "devops",
        "devops": "devops",
        "移动端": "mobile-dev",
        "移动": "mobile-dev",
        "ios": "ios-dev",
        "android": "android-dev",
        "测试": "test-dev",
        "产品": "product",
        "产品经理": "product",
        "ui": "ui-designer",
        "设计": "ui-designer",
        "设计师": "ui-designer",
        "全栈": "fullstack-dev",
        "安全": "security-dev",
        "算法": "algorithm-dev",
        "ai": "ai-dev",
        "人工智能": "ai-dev",
        "数据分析": "data-analyst",
    }

    lower = role.lower()
    if lower in common_mappings:
        return common_mappings[lower]

    # 非中文角色名(如全英文),转为小写+连字符
    cli_name = re.sub(r'[\s_]+', '-', lower)
    cli_name = re.sub(r'[^a-z0-9\-]', '', cli_name)
    cli_name = re.sub(r'-+', '-', cli_name)
    cli_name = cli_name.strip('-')

    if not cli_name:
        cli_name = "agent"

    return cli_name


def get_responsibility(cli_name: str, role_name: str) -> str:
    """根据CLI名获取职责描述,如果没有特定映射则返回默认值"""
    return DEFAULT_RESPONSIBILITIES.get(cli_name, DEFAULT_RESPONSIBILITIES["default"])


def get_script_dir() -> Path:
    """获取脚本所在目录"""
    return Path(__file__).parent.resolve()


def get_assets_dir() -> Path:
    """获取模板资源目录(脚本所在目录的 ../assets)"""
    return get_script_dir().parent / "assets"


def read_template(template_path: Path) -> str:
    """读取模板文件内容"""
    try:
        with open(template_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"[错误] 模板文件不存在: {template_path}", file=sys.stderr)
        sys.exit(1)
    except IOError as e:
        print(f"[错误] 读取模板文件失败: {e}", file=sys.stderr)
        sys.exit(1)


def replace_variables(template: str, variables: dict) -> str:
    """用字符串替换方式填充模板变量"""
    result = template
    for var_name, var_value in variables.items():
        result = result.replace(var_name, var_value)
    return result


def check_wiki_exists(wiki_dir: Path) -> bool:
    """
    检查 wiki/ 目录下是否已存在协作文件(避免覆盖)。

    检查的文件包括: project.md, status.md, workspace.md, agents/ 目录
    """
    wiki_files = ["project.md", "status.md", "workspace.md", "agents"]
    for name in wiki_files:
        if (wiki_dir / name).exists():
            return True
    return False


def ensure_dir(dir_path: Path) -> None:
    """确保目录存在,如果不存在则创建"""
    dir_path.mkdir(parents=True, exist_ok=True)


def write_file(file_path: Path, content: str) -> None:
    """将内容写入文件"""
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
    except IOError as e:
        print(f"[错误] 写入文件失败: {file_path} — {e}", file=sys.stderr)
        sys.exit(1)


def run_git_init(project_root: Path, project_name: str, agent_list: str) -> bool:
    """
    在项目根目录执行 git init 并提交初始 wiki/。

    Returns:
        bool: True 如果成功,False 如果失败(失败不退出脚本,只警告)
    """
    try:
        # 检查 git 是否可用
        subprocess.run(
            ["git", "--version"],
            check=True,
            capture_output=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("[警告] 未找到 git 命令,跳过 --git-init", file=sys.stderr)
        return False

    git_dir = project_root / ".git"
    try:
        # 如果尚未是 git 仓库,执行 git init
        if not git_dir.exists():
            subprocess.run(
                ["git", "init"],
                cwd=str(project_root),
                check=True,
                capture_output=True,
            )

        # 添加 wiki/ 目录
        subprocess.run(
            ["git", "add", "wiki/"],
            cwd=str(project_root),
            check=True,
            capture_output=True,
        )

        # 检查是否有暂存的变更(避免空提交)
        status_result = subprocess.run(
            ["git", "diff", "--cached", "--quiet"],
            cwd=str(project_root),
        )
        if status_result.returncode == 0:
            # 无暂存变更,跳过提交
            return True

        # 创建初始提交
        commit_message = (
            f"init: 创建 {project_name} 协作项目wiki\n\n"
            f"- 初始化 wiki/ 目录结构\n"
            f"- 添加项目总览、状态看板、共享工作区\n"
            f"- 创建角色上下文卡: {agent_list}\n"
            f"- 添加任务交接记录目录"
        )
        subprocess.run(
            ["git", "commit", "-m", commit_message],
            cwd=str(project_root),
            check=True,
            capture_output=True,
        )
        return True
    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode("utf-8", errors="replace") if e.stderr else "(无 stderr)"
        print(f"[警告] git 操作失败: {stderr.strip()}", file=sys.stderr)
        return False


def print_report(
    project_name: str,
    project_root: Path,
    wiki_dir: Path,
    created_files: list,
    roles: list,
    cli_names: list,
    git_initialized: bool,
) -> None:
    """打印执行报告"""
    print()
    print("=" * 60)
    print("  多CLI协作项目 Wiki 初始化完成")
    print("=" * 60)
    print()
    print(f"  项目名称 : {project_name}")
    print(f"  项目根目录 : {project_root.resolve()}")
    print(f"  Wiki目录 : {wiki_dir.resolve()}")
    if git_initialized:
        print(f"  Git状态  : 已初始化并提交初始 wiki/")
    print()
    print("-" * 60)
    print("  创建的文件列表(均位于 wiki/ 下):")
    print("-" * 60)
    for f in created_files:
        print(f"    ✓ wiki/{f}")
    print()
    print("-" * 60)
    print("  初始化的角色列表 (CLI名 ↔ 角色名):")
    print("-" * 60)
    for cli, role in zip(cli_names, roles):
        print(f"    • {cli:<20} ↔ {role}")
    print()
    print("-" * 60)
    print("  下一步操作建议:")
    print("-" * 60)
    print("    1. 编辑 wiki/project.md — 补充项目结构、重要链接和开发规范")
    print("    2. 编辑 wiki/status.md — 根据实际进度更新看板状态")
    print("    3. 各角色编辑 wiki/agents/*.md — 填写个人工作上下文")
    print("    4. 在 wiki/workspace.md 中开始记录活跃交接和讨论")
    print("    5. 项目代码与 wiki/ 并列存放在项目根目录")
    print()
    print("=" * 60)


def main() -> None:
    """主函数"""
    # ── 1. 解析命令行参数 ──
    args = parse_args()

    project_name = args.name.strip()
    roles = [r.strip() for r in args.roles.split(",") if r.strip()]
    description = args.description
    tech_stack = args.tech_stack
    project_root = Path(args.output).resolve()
    wiki_dir = project_root / "wiki"
    git_init_flag = args.git_init

    # ── 2. 验证输入 ──
    if not project_name:
        print("[错误] 项目名称不能为空", file=sys.stderr)
        sys.exit(1)

    if len(roles) == 0:
        print("[错误] 角色列表不能为空", file=sys.stderr)
        sys.exit(1)

    if len(roles) > 4:
        print(f"[错误] 角色数量不能超过4个,当前提供了 {len(roles)} 个: {', '.join(roles)}", file=sys.stderr)
        sys.exit(1)

    # ── 3. 检查模板目录 ──
    assets_dir = get_assets_dir()
    if not assets_dir.exists():
        print(f"[错误] 模板目录不存在: {assets_dir}", file=sys.stderr)
        print("       请确保 assets/ 目录与 scripts/ 目录在同一级别", file=sys.stderr)
        sys.exit(1)

    # 检查必要模板文件是否存在
    for tmpl_name in MAIN_TEMPLATES:
        tmpl_path = assets_dir / tmpl_name
        if not tmpl_path.exists():
            print(f"[错误] 模板文件不存在: {tmpl_path}", file=sys.stderr)
            sys.exit(1)

    agent_template_path = assets_dir / AGENT_TEMPLATE
    if not agent_template_path.exists():
        print(f"[错误] 角色卡模板不存在: {agent_template_path}", file=sys.stderr)
        sys.exit(1)

    # ── 4. 检查 wiki/ 是否已存在(避免覆盖) ──
    if check_wiki_exists(wiki_dir):
        print(f"[错误] wiki/ 目录已存在协作文件: {wiki_dir}", file=sys.stderr)
        print("       如需重新初始化,请先备份并删除 wiki/ 目录", file=sys.stderr)
        sys.exit(1)

    # ── 5. 转换角色名为CLI名 ──
    cli_names = [role_to_cli_name(r) for r in roles]

    # 检查CLI名是否重复
    seen = set()
    for cli in cli_names:
        if cli in seen:
            print(f"[错误] CLI名重复: '{cli}',请检查角色名称是否有冲突", file=sys.stderr)
            sys.exit(1)
        seen.add(cli)

    # ── 6. 创建目录结构 ──
    ensure_dir(project_root)
    ensure_dir(wiki_dir)
    agents_dir = wiki_dir / "agents"
    handoffs_dir = wiki_dir / "handoffs"
    ensure_dir(agents_dir)
    ensure_dir(handoffs_dir)

    created_files = []

    # ── 7. 填充主模板 ──
    now = datetime.now()
    date_project = now.strftime("%Y-%m-%d")
    date_status = now.strftime("%Y-%m-%d %H:%M")

    # 生成CLI和ROLE的变量
    main_vars_base = {
        "{PROJECT_NAME}": project_name,
        "{PROJECT_DESCRIPTION}": description,
        "{PROJECT_ROOT}": str(project_root),
        "{TECH_STACK}": tech_stack,
    }
    role_labels = ["A", "B", "C", "D"]
    for i, label in enumerate(role_labels):
        if i < len(cli_names):
            main_vars_base[f"{{CLI_{label}}}"] = cli_names[i]
            main_vars_base[f"{{ROLE_{label}}}"] = roles[i]
        else:
            main_vars_base[f"{{CLI_{label}}}"] = ""
            main_vars_base[f"{{ROLE_{label}}}"] = ""

    # project.md — 使用日期格式 YYYY-MM-DD
    project_vars = dict(main_vars_base)
    project_vars["{DATE}"] = date_project
    project_template = read_template(assets_dir / "project.md.template")
    project_content = replace_variables(project_template, project_vars)
    write_file(wiki_dir / "project.md", project_content)
    created_files.append("project.md")

    # status.md — 使用日期时间格式 YYYY-MM-DD HH:MM
    status_vars = dict(main_vars_base)
    status_vars["{DATE}"] = date_status
    status_template = read_template(assets_dir / "status.md.template")
    status_content = replace_variables(status_template, status_vars)
    write_file(wiki_dir / "status.md", status_content)
    created_files.append("status.md")

    # workspace.md — 不需要特殊日期处理
    workspace_template = read_template(assets_dir / "workspace.md.template")
    workspace_content = replace_variables(workspace_template, main_vars_base)
    write_file(wiki_dir / "workspace.md", workspace_content)
    created_files.append("workspace.md")

    # ── 8. 填充角色卡模板(每个角色一个文件) ──
    agent_template = read_template(agent_template_path)

    for cli_name, role_name in zip(cli_names, roles):
        agent_vars = {
            "{CLI_NAME}": cli_name,
            "{ROLE}": role_name,
            "{RESPONSIBILITY}": get_responsibility(cli_name, role_name),
        }
        # agent模板中也使用了 CLI_A 等变量,需要同步填充
        for i, label in enumerate(role_labels):
            if i < len(cli_names):
                agent_vars[f"{{CLI_{label}}}"] = cli_names[i]
            else:
                agent_vars[f"{{CLI_{label}}}"] = ""

        agent_content = replace_variables(agent_template, agent_vars)
        agent_file = agents_dir / f"{cli_name}.md"
        write_file(agent_file, agent_content)
        created_files.append(f"agents/{cli_name}.md")

    # handoffs/ 目录已创建,不需要初始文件
    created_files.append("handoffs/")

    # ── 9. Git 初始化(可选) ──
    git_initialized = False
    if git_init_flag:
        agent_list_str = ", ".join(cli_names)
        git_initialized = run_git_init(project_root, project_name, agent_list_str)

    # ── 10. 打印执行报告 ──
    print_report(
        project_name,
        project_root,
        wiki_dir,
        created_files,
        roles,
        cli_names,
        git_initialized,
    )


if __name__ == "__main__":
    main()
