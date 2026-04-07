# my-wiki 安装脚本 (Windows PowerShell)
# 用法: .\install.ps1

$skillName = "my-wiki"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "my-wiki 安装程序" -ForegroundColor Cyan
Write-Host ""

# 检查 Python
try {
    $pythonVersion = & python --version 2>&1
    Write-Host "[OK] Python: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "[错误] 未检测到 Python。请先安装 Python 3.10+" -ForegroundColor Red
    exit 1
}

# 选择安装目标平台
Write-Host ""
Write-Host "选择安装目标平台:"
Write-Host "  1) WorkBuddy   (~\.workbuddy\skills\my-wiki)"
Write-Host "  2) Claude Code  (~\.claude\skills\my-wiki)"
Write-Host "  3) OpenCode     (~\.config\opencode\skills\my-wiki)"
Write-Host "  4) OpenClaw     (~\.openclaw\skills\my-wiki)"
Write-Host "  5) 自定义路径"
Write-Host ""
$choice = Read-Host "请选择 [1-5, 默认 1]"
if (-not $choice) { $choice = "1" }

switch ($choice) {
    "1" { $targetDir = "$env:USERPROFILE\.workbuddy\skills\$skillName" }
    "2" { $targetDir = "$env:USERPROFILE\.claude\skills\$skillName" }
    "3" { $targetDir = "$env:USERPROFILE\.config\opencode\skills\$skillName" }
    "4" { $targetDir = "$env:USERPROFILE\.openclaw\skills\$skillName" }
    "5" {
        $customPath = Read-Host "请输入安装路径"
        $targetDir = Join-Path $customPath $skillName
    }
    default {
        Write-Host "无效选择，默认安装到 WorkBuddy"
        $targetDir = "$env:USERPROFILE\.workbuddy\skills\$skillName"
    }
}

Write-Host ""
Write-Host "目标路径: $targetDir"

# 创建目录
$parentDir = Split-Path -Parent $targetDir
if (-not (Test-Path $parentDir)) {
    New-Item -ItemType Directory -Path $parentDir -Force | Out-Null
}

# 检查是否已存在
if (Test-Path $targetDir) {
    Write-Host "[警告] 目标目录已存在: $targetDir" -ForegroundColor Yellow
    $confirm = Read-Host "是否覆盖？(y/N)"
    if ($confirm -ne "y") {
        Write-Host "安装已取消。"
        exit 0
    }
    Remove-Item -Recurse -Force $targetDir
}

# 复制文件
Copy-Item -Recurse -Force $scriptDir $targetDir
Write-Host "[OK] 已复制到: $targetDir" -ForegroundColor Green

# 验证脚本
$scripts = @("init.py", "ingest_prepare.py", "validate_page.py", "lint.py", "status.py", "graph.py")
foreach ($script in $scripts) {
    $scriptPath = Join-Path $targetDir "scripts\$script"
    if (Test-Path $scriptPath) {
        Write-Host "[OK] scripts/$script" -ForegroundColor Green
    } else {
        Write-Host "[错误] scripts/$script 未找到" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "安装完成！在对应平台中说`"帮我初始化一个知识库`"开始使用。" -ForegroundColor Cyan
