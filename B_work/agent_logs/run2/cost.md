# RUN2 费用与用量记录

- **主模型**：`gemini-3.5-flash-lite`
- **计费方式**：Google AI Studio 官方 API（按量计费）
- **Token 用量统计（来自 `gemini-cli` `stream-json` 汇总事件）**：
  - 总 Tokens（含辅助路由）：`4,317,449`
  - 主模型 `gemini-3.5-flash-lite`：
    - 非缓存输入（`input`）：`332,897`
    - 命中缓存输入（`cached`）：`3,930,966`
    - 输出（`output_tokens`，含思考）：`5,401`
    - 小计：`4,295,902`
  - CLI 内部辅助模型 `gemini-3-flash-preview`（如主题摘要）：
    - 输入：`19,865` ｜ 输出：`385` ｜ 小计：`21,547`
- **理论单价估算（主模型）**：约 `$0.231`（按公开单价 Input `$0.3/M`、Cached `$0.03/M`、Output `$2.5/M`）
- **实际费用备注**：¥2.05（含少量 `gemini-3-flash-preview`）
