#!/bin/bash
echo "=== 重启错题收割服务 ==="
echo ""

# 停止服务
echo "1. 停止服务..."
launchctl unload ~/Library/LaunchAgents/com.user.errorharvester.plist 2>/dev/null

# 等待
sleep 1

# 启动服务
echo "2. 启动服务..."
launchctl load ~/Library/LaunchAgents/com.user.errorharvester.plist

# 等待
sleep 2

# 检查状态
echo ""
echo "3. 服务状态:"
launchctl list | grep errorharvester

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ 服务运行正常"
    echo ""
    echo "查看实时日志:"
    echo "  tail -f ~/my_first_script/errorharvester.err"
else
    echo ""
    echo "❌ 服务未运行，请检查配置"
fi
