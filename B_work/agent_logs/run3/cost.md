# RUN3 费用与用量记录

- **主模型**：`gemini-3.8-flash`
- **计费方式**：Google AI Studio 官方 API（按量计费）
- **Token 用量统计（来自 `gemini-cli` `stream-json` 汇总事件）**：
  - 总 Tokens（含辅助路由）：`10,238,033`
  - 主模型 `gemini-3.8-flash`：
    - 非缓存输入（`input`）：`1,082,345`
    - 命中缓存输入（`cached`）：`8,994,285`
    - 输出（`output_tokens`，含思考）：`13,154`
    - 小计：`10,145,388`
  - CLI 内部辅助模型 `gemini-3-flash-preview`（如主题摘要）：
    - 输入：`88,174` ｜ 输出：`855` ｜ 小计：`92,645`
- **理论单价估算（主模型）**：约 `$1.536`（按公开单价 Input `$0.75/M`、Cached `$0.075/M`、Output `$3.75/M`）
- **实际费用备注**：¥11.93（含少量 `gemini-3-flash-preview`）
