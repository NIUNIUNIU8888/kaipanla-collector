# 先看这里：生成 Windows 免 Python 版

本压缩包是 Windows EXE 的完整构建项目。当前交付环境不是 Windows，因此这里不能直接编译或验证 Windows 原生 EXE；请用下面的 Windows 云端构建步骤生成最终程序。你的日常使用电脑不需要安装 Python。

## 你需要准备

- 一个可登录的 GitHub 网页账号（不需要安装 Git，也不需要连接 ChatGPT 插件）。
- 本压缩包中的全部项目文件。

## 第一步：创建空仓库

1. 用浏览器打开 `https://github.com` 并登录。
2. 点击右上角 `+` → `New repository`。
3. 仓库名称可填 `kaipanla-market-collector`。
4. 选择 Private 或 Public 均可；不要勾选 README、License、.gitignore 初始化选项。
5. 点击 `Create repository`。

## 第二步：上传项目源文件

在新仓库主页点击 `Add file` → `Upload files`，把本压缩包中 `kaipanla_windows_app` 文件夹里的以下文件上传到仓库根目录：

- `app.py`
- `collector_core.py`
- `KaipanlaCollector.spec`
- `requirements.txt`
- `VERSION.txt`
- `README.md`

拖入后点击 `Commit changes`。

## 第三步：添加 Windows 构建流程

1. 回到仓库主页，点击 `Add file` → `Create new file`。
2. 文件名完整填写：`.github/workflows/build-windows.yml`
3. 打开本压缩包中的 `.github/workflows/build-windows.yml`，复制全部内容粘贴到网页编辑框。
4. 点击 `Commit changes`。

注意：文件路径必须是 `.github/workflows/build-windows.yml`，不要把它放在仓库根目录。

## 第四步：运行云端构建

1. 打开仓库顶部 `Actions` 标签页。
2. 左侧选择 `Build Windows EXE`。
3. 点击 `Run workflow` → 再点绿色的 `Run workflow`。
4. 等待任务完成（绿色对勾）。打开这次运行记录，在页面底部 `Artifacts` 区域下载 `KaipanlaCollector-Windows`。
5. 解压后得到 `KaipanlaCollector.exe`。普通使用者电脑无需安装 Python 和 Tesseract。

构建失败时，打开失败的任务步骤，把错误日志文本复制出来即可据此排查。不要发送 GitHub 密码或访问令牌。

## 第五步：在自己的电脑运行

1. 打开并登录开盘啦 Windows 客户端。
2. 手动进入「市场情绪」页面，并切换到要采集的起始日期。
3. 确保 APP 窗口完整显示且不要最小化；建议先按截图相近的窗口尺寸测试。
4. 双击 `KaipanlaCollector.exe`，设置 APP 当前日期、回溯天数和保存目录。
5. 第一次请只采集 1 天。确认截图确实对应目标页面后，再增加天数。

## 当前 V1 功能边界

- 自动打开/采集市场情绪页面。
- 进入涨停表现列表，依次采集一板、二板、三板、四板、更高五档，并滚动保存可见页面。
- 保存 PNG 截图、OCR 原始文字、CSV 索引和运行清单。
- 目前没有将所有指标解析成经过逐项核对的结构化数值，也没有自动深入每个涨停原因对应的板块详情。后续需要依据你电脑上真实运行的页面结果校准点击位置和识别字段。

## 重要提醒

- APP 版本、窗口大小、Windows 显示缩放或弹窗变化都可能造成点击坐标偏移；首次务必小范围测试。
- 采集期间不要使用鼠标键盘操作其他窗口。鼠标移到屏幕左上角可触发 PyAutoGUI 紧急停止；也可以恢复采集器窗口后点击“停止”。
- 原始 OCR 可能误识别股票代码、简称、涨停时间和金额，截图必须保留以便抽查。
- 请遵守开盘啦用户协议、账号权限和数据使用限制。本工具只模拟已登录客户端中的常规人工操作，不绕过登录或付费限制。
