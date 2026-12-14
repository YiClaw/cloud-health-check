# Cloud Health Check（云体检师）

![Python 3](https://img.shields.io/badge/Python-3.x-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Version](https://img.shields.io/badge/version-1.0.0-orange.svg)

> 把导出的监控告警 / 故障复盘 / SOP/IaC / 资源清单 / 云账单，变成可核对、不越界的排障流程、应急预案、容灾演练、运维 SOP、健康巡检与成本分析文档。
> **不连云 API、不需要密钥、不碰生产资源。**

姊妹技能：[cloud-quote-master](https://github.com/YiClaw/cloud-quote-master)（云报价通）负责采购前实时询价出报价表；本技能负责采购后运营期的分析与文档。采购前用报价通、运营后用体检师，首尾衔接但不合并。

## 它能做什么

| 材料 | 产出 |
|---|---|
| 云账单 CSV / Excel | 成本分布、疑似闲置识别、优化建议 |
| 资源导出 CSV | 资源清单、分布、健康度巡检 |
| 监控告警 / 故障复盘 | 排障流程、应急预案、容灾演练 |
| 发布 / 回滚 / 扩容 SOP、IaC 配置 | 文档整理与改进建议 |

它的核心不是"给出漂亮结论"，而是**让结论强度不超过数据强度**：

- 没有利用率 / 业务依赖数据 → 只标"疑似闲置/待核查"，不写"可删除"
- 无告警或低账单 → 不证明健康
- 多周期 / 多币种 → 分组汇总，不直接合计、不自行折算汇率
- 解析失败 → 保留源文件并指出行号，不输出"0成本 / 全部健康"
- 删除、变更、发布类动作 → 只给方案、请求人工确认，绝不执行

## 安装

```bash
git clone https://github.com/YiClaw/cloud-health-check.git
```

然后放到你的 AI 编码助手的技能目录（Claude Code / Codex / Cursor 等）：

```bash
# Claude Code
cp -R cloud-health-check ~/.claude/skills/

# Codex
cp -R cloud-health-check ~/.codex/skills/

# 或按你所用平台的 skills 目录约定放置
```

只需要 Python 3 标准库。要处理 Excel 输入时，额外安装 `openpyxl`。

## 用法

### 方式一：直接让 AI 分析

把账单或资源清单导出为 CSV/JSON，对 AI 说：

> "这是这个月的云账单，帮我看看花了多少、哪些能省？"

技能会被自动触发，先核对字段与口径，再产出报告。

### 方式二：手动跑离线汇总脚本

先把账单整理成字段契约格式（见 `references/billing-contract.md`）：每行需 `period`（周期）、`currency`（币种）、`amount`（金额，CSV 用十进制字符串）。

```bash
python3 scripts/summarize_billing.py examples/billing-sample.json
```

### 输入样例（`examples/billing-sample.json`）

```json
[
  {"period": "2026-11", "currency": "CNY", "amount": "1250.50"},
  {"period": "2026-11", "currency": "CNY", "amount": "380.00"},
  {"period": "2026-11", "currency": "USD", "amount": "120.75"},
  {"period": "2026-12", "currency": "CNY", "amount": "-95.00"},
  {"period": "2026-12", "currency": "CNY", "amount": "2040.25"},
  {"period": "2026-12", "currency": "USD", "amount": "88.40"},
  {"period": "2026-12", "currency": "CNY", "amount": "invalid"}
]
```

### 真实输出（上述样例实际运行结果，exit code = 2）

```json
{
  "groups": [
    {"period": "2026-11", "currency": "CNY", "amount": "1630.50"},
    {"period": "2026-11", "currency": "USD", "amount": "120.75"},
    {"period": "2026-12", "currency": "CNY", "amount": "1945.25"},
    {"period": "2026-12", "currency": "USD", "amount": "88.40"}
  ],
  "input_rows": 7,
  "valid_rows": 6,
  "invalid_rows": [
    {"source_row": 7, "reason": "amount无效"}
  ],
  "status": "partial",
  "scope": "所给账单样本；未验证资源健康；不同币种未折算"
}
```

注意几个行为：

- `groups` 按 (period, currency) 分开，CNY 与 USD 没有混算
- 负数 `-95.00` 保留符号，没有被抹平
- 第 7 行非法金额单列并保留源行号，没有被当成 0
- `status: partial` + exit 2 如实反映部分失败，没有宣称全量通过
- `scope` 明说"未验证资源健康"——账单金额不能证明健康、闲置或可删除

### 退出码约定

| 退出码 | 含义 |
|---|---|
| 0 | 全部行合法 |
| 2 | 部分或全部行失败（含空输入、非法根类型、文件不存在） |

## 文件结构

```
cloud-health-check/
├── SKILL.md                       # 技能主文件（触发条件、步骤、铁律）
├── README.md                      # 本说明
├── LICENSE                        # MIT 开源许可
├── references/
│   └── billing-contract.md        # 账单字段契约与失败分支
├── templates/
│   └── cloud-analysis.md          # 报告结构模板（四段式）
├── examples/
│   ├── billing-sample.json        # 可运行样例账单
│   ├── case-success.md            # 成功案例
│   └── case-failure.md            # 失败案例（反面教材）
└── scripts/
    └── summarize_billing.py       # 离线成本汇总脚本
```

## 报告模板

每份报告固定四段输出，避免"想让结论显得有用"而过度推断：

1. **已证实事实** —— 有数据支撑的结论，附来源、周期、分母
2. **待核查推断** —— 疑似闲置候选，附资源ID、指标/单位/窗口、业务依赖与缺项
3. **范围限制** —— 哪些结论本次数据算不出
4. **下一步只读核查** —— 补什么数据能推进判断

## 边界声明

这是**分析型**技能，不是云管理自动化工具：

- 不接收 AK/SK，不调用任何云 API
- 不删除资源、不改配置/权限、不发布回滚、不动数据库和备份策略
- 本机磁盘/端口检查结果只描述执行主机，不代表云主机健康
- 所有高风险动作只给方案、请求人工确认

## 作者

**YiClaw** — 云运维 / AIOps 实践者

_（AI 辅助创作，agent_created: true）_
