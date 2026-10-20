# mhealth

当前版本：source-completion-20261020。

样本：9,526；训练/验证/测试：5,865/1,828/1,833。

所有实际观测掩码统一放在masks/，保持NumPy uint8位打包、little位序、样本×45条件×字节的格式。

- masks/observed_masks.npy：实际观测位掩码。
- masks/metadata.json：掩码形状、位序、索引校验与分组说明。
- masks/conditions.json：45个保留率、模式和种子条件。
- masks/unit_counts.npy：每条样本实际观测单元数；解码时按此截断。
- index.jsonl、metadata.json、normalization.json：当前索引、字段与训练集归一化。
- values.npy或images/：原始参考值；缺测、标签和辅助信号保持其原有存储格式。
- examples/：三种模式的20%观测示例；quality/qa_report.json为当前检查结果。

MHEALTH：活动0及活动段尾部均已纳入，完整保留10人、23通道与1215745行。

尾段不填造真值；只对掩码存储的末尾位补零。过滤某个划分后仍按原始行号（或mask_array_index）读取掩码。完整参考仅作监督/评价，输入使用观测掩码。

统一读取示例见上级README.md。历史质量附件的适用范围见quality/HISTORICAL_ARTIFACTS.md。
