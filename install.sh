#!/usr/bin/env bash
# my-wiki 安装脚本 (Linux/macOS)
# 用法: chmod +x install.sh && ./install.sh

set -euo pipefail

SKILL_NAME="my-wiki"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_INSTALL_DIR="$HOME/.workbuddy/skills"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}my-wiki 安装程序${NC}"
echo ""

# 检测 Python
if command -v python3 &>/dev/null; then
    PY_VERSION=$(python3 --version 2>&1)
    PYTHON="python3"
    echo -e "${GREEN}[OK] Python: $PY_VERSION${NC}"
elif command -v python &>/dev/null; then
    PY_VERSION=$(python --version 2>&1)
    PYTHON="python"
    echo -e "${GREEN}[OK] Python: $PY_VERSION${NC}"
else
    echo -e "${RED}[错误] 未检测到 Python。请先安装 Python 3.10+${NC}"
    exit 1
fi

# 选择安装目标平台
echo ""
echo "选择安装目标平台:"
echo "  1) WorkBuddy   (~/.workbuddy/skills/my-wiki)"
echo "  2) Claude Code  (~/.claude/skills/my-wiki)"
echo "  3) OpenCode     (~/.config/opencode/skills/my-wiki)"
echo "  4) OpenClaw     (~/.openclaw/skills/my-wiki)"
echo "  5) 自定义路径"
echo ""
read -rp "请选择 [1-5, 默认 1]: " CHOICE
CHOICE="${CHOICE:-1}"

case "$CHOICE" in
    1) INSTALL_DIR="$HOME/.workbuddy/skills/$SKILL_NAME" ;;
    2) INSTALL_DIR="$HOME/.claude/skills/$SKILL_NAME" ;;
    3) INSTALL_DIR="$HOME/.config/opencode/skills/$SKILL_NAME" ;;
    4) INSTALL_DIR="$HOME/.openclaw/skills/$SKILL_NAME" ;;
    5)
        read -rp "请输入安装路径: " CUSTOM_PATH
        INSTALL_DIR="$CUSTOM_PATH/$SKILL_NAME"
        ;;
    *) echo "无效选择，默认安装到 WorkBuddy"; INSTALL_DIR="$HOME/.workbuddy/skills/$SKILL_NAME" ;;
esac

echo ""
echo "目标路径: $INSTALL_DIR"

# 创建目录
mkdir -p "$(dirname "$INSTALL_DIR")"

# 检查是否已存在
if [ -d "$INSTALL_DIR" ]; then
    echo -e "${YELLOW}[警告] 目标目录已存在: $INSTALL_DIR${NC}"
    read -rp "是否覆盖？(y/N): " CONFIRM
    if [ "$CONFIRM" != "y" ] && [ "$CONFIRM" != "Y" ]; then
        echo "安装已取消。"
        exit 0
    fi
    rm -rf "$INSTALL_DIR"
fi

# 复制文件
cp -r "$SCRIPT_DIR" "$INSTALL_DIR"
echo -e "${GREEN}[OK] 已复制到: $INSTALL_DIR${NC}"

# 验证脚本
SCRIPTS=("init.py" "ingest_prepare.py" "validate_page.py" "lint.py" "status.py" "graph.py")
for script in "${SCRIPTS[@]}"; do
    script_path="$INSTALL_DIR/scripts/$script"
    if [ -f "$script_path" ]; then
        echo -e "${GREEN}[OK] scripts/$script${NC}"
    else
        echo -e "${RED}[错误] scripts/$script 未找到${NC}"
    fi
done

echo ""
echo -e "${CYAN}安装完成！在对应平台中说\"帮我初始化一个知识库\"开始使用。${NC}"
