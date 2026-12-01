# 员工出勤看板与数据处理（脱敏示例）

本项目包含员工出勤分析脚本，以及宏版和无宏版的脱敏看板样例，供学习、复用和二次开发。

## 文件

- `员工出勤分析数据处理代码.py`：读取本地出勤明细和组织映射，整理并导出分析数据。
- `员工出勤情况看板_已脱敏.xlsm`：保留 VBA 的脱敏工作簿。上传副本已清除工作簿位置和作者类元数据；VBA 项目保持原样。
- `员工出勤情况看板_公开版.xlsx`：无宏版样例，不含密码管理工作表；宏代码、本机路径元数据和透视缓存中的原部门标签已从公开副本中移除或替换。
- `organization_config.example.json`：本地配置模板，不含真实组织名称或数据路径。

## 安全与数据说明

宏版工作簿由维护者作为脱敏版本提供；无宏 `.xlsx` 版可用于不执行宏的查看场景。工作簿仍包含逐人出勤明细，脱敏不等于完全匿名。使用或转发前，请确认数据授权和隐私要求。

本项目不提供原始考勤数据、真实组织映射或本地配置。请勿将真实数据、`organization_config.local.json`、生成的明细文件或映射表提交到 GitHub。

## 运行脚本

1. 安装依赖：

   ```bash
   python -m pip install -r requirements.txt
   ```

2. 将 `organization_config.example.json` 复制为 `organization_config.local.json`，再填写本机路径和组织映射值。该本地文件已被 `.gitignore` 排除。

3. 把出勤源工作簿放入配置中的 `paths.attendance_folder` 目录。该目录应只放脚本要读取的出勤工作簿。另需提供排除名单和部门映射工作簿。

4. 在项目目录运行：

   ```bash
   python "员工出勤分析数据处理代码.py"
   ```

脚本默认读取与代码同目录的 `organization_config.local.json`。也可以通过 `OVERTIME_ORG_CONFIG` 环境变量指定其他 JSON 配置文件。相对数据路径按启动脚本时的当前目录解析。

脚本会把结果写到 `paths.output_file`。如果配置了 `paths.diagnostic_output_file`，检测到中心字段空值时还会导出相应诊断行；默认值为 `null`，不会生成诊断文件。

## 配置字段

- `paths.attendance_folder`：包含出勤源工作簿的目录。
- `paths.exclude_file`：排除名单工作簿。
- `paths.department_mapping_file`：部门映射工作簿。
- `paths.output_file`：分析结果输出文件。
- `paths.diagnostic_output_file`：可选的诊断明细输出路径；不需要时设为 `null`。
- `companies`、`departments`、`segments`、`center_labels`：与你的输入数据一致的组织名称和分类标签。

源工作簿的工作表名和列名按脚本中的字段设置。若你的数据结构不同，需要相应调整脚本。

## 许可

本项目采用 MIT License。样例工作簿中的数据和第三方组件仍受各自适用的隐私、授权和许可要求约束。
