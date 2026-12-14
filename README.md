> 新手请先阅读同目录的《先看这里_生成Windows程序.md》，按网页步骤获取免安装 EXE。

# 开盘啦市场情绪采集器 V1.0

Windows 桌面自动化工具。通过已登录的开盘啦客户端模拟正常鼠标操作，保存市场情绪页面、涨停列表页面截图及 OCR 原始文本。不调用未知接口，不绕过登录、付费或其他访问限制。

## 重要：V1 当前能力边界

- 可采集：市场情绪数据分析页面截图/OCR；涨停表现里的“一板、二板、三板、四板、更高”五档列表截图/OCR。
- 可向前逐日回溯，但要求启动时 APP 页面已手动选中与界面填写一致的日期。
- 目前输出的是页面截图和 OCR 原文，不应把它视为已验证的完整结构化数值数据库。
- V1 暂未自动深入每只股票的涨停原因/板块详情，也不会自动解析板块成分股；这些需要根据真实客户端运行结果做下一阶段定位与字段校验。

## 如何取得 EXE（无需在自己的电脑安装 Python）

本项目包含 GitHub Actions Windows 云端构建配置。构建时 Python 只安装在 GitHub 的 Windows 构建机器上：

1. 在 GitHub 网页创建一个新的空仓库。
2. 将本项目文件夹中的全部内容上传到仓库根目录，保留 `.github/workflows/build-windows.yml` 的目录结构，然后提交。
3. 打开仓库的 **Actions** 页面，选择 **Build Windows EXE**。
4. 点击 **Run workflow**，等待构建结束。
5. 打开完成的任务，在页面底部 **Artifacts** 下载 `KaipanlaCollector-Windows`。
6. 解压得到 `KaipanlaCollector.exe`。用户电脑不需要安装 Python 或 Tesseract。

## 使用方法

1. 打开开盘啦 Windows 客户端并登录。
2. 将 APP 窗口保持可见，不要最小化；建议使用与采集时一致的窗口尺寸和显示缩放。
3. 手动进入「市场情绪」页面，并将页面日期切换为希望采集的起始日期。
4. 双击 `KaipanlaCollector.exe`。
5. 填写 APP 当前显示日期、回溯天数和输出目录。
6. 如果已停留在「市场情绪」页，勾选对应选项；否则从首页开始。
7. 建议先测试 1 天，确认页面位置和翻页行为正常后再扩大范围。

## 输出文件

默认保存到“文档\开盘啦采集结果”：

- `YYYY-MM-DD\01_market_sentiment.png/.txt`：市场情绪页面。
- `YYYY-MM-DD\02_limitup_一板/二板/三板/四板/更高_pNN.png/.txt`：各连板档位各页。
- `market_sentiment_raw.csv`：市场情绪页面 OCR 原文索引。
- `limitup_list_raw.csv`：涨停列表页面 OCR 原文索引。
- `run_manifest.json`：本次运行信息。

## 安全与使用提醒

- 本工具只操作你已登录且有权限访问的桌面客户端。
- 采集期间不要使用鼠标键盘操作其他窗口；鼠标移至屏幕左上角可触发 PyAutoGUI 紧急停止，也可点击程序内的“停止”。
- APP 更新、窗口大小/显示比例变化、弹窗或布局变化都可能造成点击偏移。若采集到的页面不对，请停止运行，不要继续批量采集。
- OCR 可能错认数字、股票简称和中文概念。原始截图应保留并抽样核对，不能直接当作交易数据。
- 请遵守开盘啦软件的用户协议、数据授权及使用限制。

## 开发者本地构建（可选）

需要 Windows Python 3.11、依赖和 Tesseract OCR；普通使用者不需要执行这一步。配置 `TESSERACT_HOME` 后运行：

```powershell
python -m pip install -r requirements.txt
python -m pip install pyinstaller
pyinstaller --noconfirm --clean KaipanlaCollector.spec
```
