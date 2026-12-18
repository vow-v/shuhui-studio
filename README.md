# 数绘 ShuHui · 数据探索工作台

> 一份表格，一页洞察。

**在线体验：** <https://shuhui-studio.streamlit.app>  
**GitHub 仓库：** <https://github.com/vow-v/shuhui-studio>

数绘是一个用 **Streamlit** 构建的数据探索 Web 应用。上传 CSV / TSV 后，它会自动识别日期、类别和数值字段，生成关键指标、趋势图、结构占比、领跑者排行和三条自动计算的线索。内置示例数据可以直接体验。

![数绘 ShuHui 界面预览](docs/preview.png)

## 能做什么

- **自动字段识别**：识别日期列、数值列和适合分组/筛选的低基数类别列，并自动选择默认的核心指标。
- **关键指标总览**：记录数、指标合计/均值、分组数，支持指标切换、日期筛选和分组筛选。
- **交互探索**：类别对比、时间趋势、数值分布、变量关系四类图表，自定义指标、聚合方式、时间粒度、Top N、分箱数和着色字段。
- **自动线索**：根据当前筛选结果计算最高占比、时间峰值、领跑维度和数据完整度。完全在应用内计算，不调用任何外部模型。
- **数据明细与字段体检**：查看筛选后的表格，导出带 BOM 的 UTF-8 CSV；查看字段类型、非空数、缺失率、唯一值和数值分布。
- **桌面与移动端**：响应式布局，移动端侧边栏自动收起。
- **开箱即用**：内置 960 行、2025 年全年、5 个品类的咖啡零售示例数据。

## 示例数据

内置数据为虚构的“星野咖啡”2025 年订单样例，包含订单编号、日期、城市、门店、品类、商品、渠道、数量、单价、销售额、会员和评分字段，覆盖 12 个月和 5 个品类。数据由 `scripts/make_demo_data.py` 使用固定随机种子生成，可复现。

## 本地运行

建议 Python 3.12 及以上（本项目在 Python 3.14、Streamlit 1.68.0 下开发与测试）。

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

浏览器打开 <http://localhost:8501>。

可选：重新生成示例数据。

```bash
python scripts/make_demo_data.py
```

## 部署到 Streamlit Community Cloud

1. 将本仓库推送到 GitHub。
2. 登录 [Streamlit Community Cloud](https://share.streamlit.io)，点击 **Create app**。
3. 选择 GitHub 仓库、分支和入口文件 `app.py`。
4. 在部署设置中选择 Python 3.12+，点击 **Deploy**。
5. 应用会获得一个 `https://<app-name>.streamlit.app` 域名；你可以在应用的 **Settings → General → Custom subdomain** 中自定义子域名。

无需额外配置 Secrets，也不需要数据库或外部 API Key。

## 数据处理约定

- 支持 UTF-8（含 BOM）、GBK/GB18030、Big5 等常见编码，自动尝试识别逗号、分号、Tab、竖线分隔。
- 单个文件上限 30 MB、200,000 行（与 `.streamlit/config.toml` 中的上传上限保持一致）。
- 自动尝试把 “2025-01-01”“2025/1/1”“2025年1月1日” 等文本解析为日期。
- 对 95% 以上可解析为数字的文本列自动转为数值，同时清理货币符号与千分位。
- 不自动删除重复记录，也不修改原始数值关系；筛选只影响当前视图和导出文件。

## 隐私说明

上传文件的内容只会发送到 Streamlit 应用运行时的服务器内存中处理，不会被写入代码仓库或数据库。应用使用 `st.cache_data` 在进程内存中缓存解析结果以提升交互速度，因此请不要在公共部署环境中上传高度敏感的数据。

## 项目结构

```text
.
├── app.py                       # Streamlit 应用主体
├── requirements.txt             # 固定依赖版本
├── LICENSE                      # MIT
├── .streamlit/
│   └── config.toml              # 主题与上传限制
├── data/
│   └── xingye_cafe_2025.csv     # 内置示例数据
├── scripts/
│   └── make_demo_data.py        # 示例数据生成脚本
└── docs/
    └── preview.png              # 界面预览
```

## 技术栈

- [Streamlit](https://streamlit.io/) 1.68.0
- [pandas](https://pandas.pydata.org/) 3.1.2
- [NumPy](https://numpy.org/) 2.5.5
- [Plotly](https://plotly.com/python/) 7.2.0

## License

[MIT](LICENSE)
