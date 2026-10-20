# electricity

当前版本：source-completion-20261020。

样本：1,079；训练/验证/测试：1,016/21/42。

所有实际观测掩码统一放在masks/，保持NumPy uint8位打包、little位序、样本×45条件×字节的格式。

- masks/observed_masks.npy：实际观测位掩码。
- masks/metadata.json：掩码形状、位序、索引校验与分组说明。
- masks/conditions.json：45个保留率、模式和种子条件。
- masks/unit_counts.npy：每条样本实际观测单元数；解码时按此截断。
- index.jsonl、metadata.json、normalization.json：当前索引、字段与训练集归一化。
- values.npy或images/：原始参考值；缺测、标签和辅助信号保持其原有存储格式。
- examples/：三种模式的20%观测示例；quality/qa_report.json为当前检查结果。

电力：保留370用户参考值，主有效掩码仍为348个训练支持用户；完整来源有效性另存source_valid_mask.npy。

尾段不填造真值；只对掩码存储的末尾位补零。过滤某个划分后仍按原始行号（或mask_array_index）读取掩码。完整参考仅作监督/评价，输入使用观测掩码。

统一读取示例见上级README.md。历史质量附件的适用范围见quality/HISTORICAL_ARTIFACTS.md。
