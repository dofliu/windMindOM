/**
 * AssigneeSelect — 選派工對象（WMOM-20261210-05，取代以前要填技師 UUID 的輸入框）。
 *
 * 清單來自 `useAssignees`：有人登入時是後端的員工與組長帳號，沒有登入時是開發用的模擬身分。
 * 工單已經指派過的人即使不在清單裡（模擬維修班、停用的帳號）也列出來並預設選它。
 * 建立工單與派工對話框共用。
 */

import React from 'react';
import { Field, Select } from '../ui';
import { describeAssignee, useAssignees } from '../../hooks/useAssignees';
import { authRoleLabel } from '../../utils/roleAccess';

interface AssigneeSelectProps {
  /** 選的人的 id；空字串＝沒有選（`emptyLabel` 那一項）。 */
  value: string;
  onChange: (id: string) => void;
  /** 工單目前指派的人：列在清單裡（不在清單的也列）、標「目前指派」。 */
  currentAssigneeId?: string | null;
  /** 空值那一項的文字；不給就不列空值（已經有指派的工單派工時）。 */
  emptyLabel?: string;
  label: string;
  ariaLabel: string;
  lang: 'zh' | 'en';
}

const AssigneeSelect: React.FC<AssigneeSelectProps> = ({
  value,
  onChange,
  currentAssigneeId,
  emptyLabel,
  label,
  ariaLabel,
  lang,
}) => {
  const { options, loading, error } = useAssignees();
  const ui = (en: string, zh: string) => (lang === 'zh' ? zh : en);
  const currentTag = ui(' — current', '（目前指派）');

  const choices: { value: string; label: string }[] = [];
  if (emptyLabel !== undefined) choices.push({ value: '', label: emptyLabel });
  if (currentAssigneeId && !options.some(option => option.id === currentAssigneeId)) {
    choices.push({
      value: currentAssigneeId,
      label: describeAssignee(currentAssigneeId, options, lang) + currentTag,
    });
  }
  for (const option of options) {
    const role = authRoleLabel(option.role, lang);
    const text = lang === 'zh' ? `${option.name}（${role}）` : `${option.name} (${role})`;
    choices.push({
      value: option.id,
      label: option.id === currentAssigneeId ? text + currentTag : text,
    });
  }

  let hint: string | undefined;
  if (loading) {
    hint = ui('Loading the people you can assign…', '正在讀取可以派工的人…');
  } else if (error) {
    hint = ui(`Could not load the people you can assign: ${error}`, `讀不到可以派工的人：${error}`);
  } else if (options.length === 0) {
    hint = ui(
      'No employee or leader accounts yet — an administrator can add them with tools/manage_users.py.',
      '還沒有員工或組長的帳號：請管理員用 tools/manage_users.py 建立。',
    );
  }

  return (
    <Field label={label} hint={hint} fullWidth>
      <Select value={value} options={choices} onChange={onChange} ariaLabel={ariaLabel} fullWidth />
    </Field>
  );
};

export default AssigneeSelect;
