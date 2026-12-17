/**
 * roleAccess：登入角色看得到哪些頁面（WMOM-20261210-05）。
 *
 * 只給主管的頁面（成本模型、報表、營運、故障模擬、情境庫）其他角色不列；沒有登入時照舊全部顯示。
 * 情境庫與「看不看得到答案」是 WMOM-20261210-16 加的。
 */

import { describe, expect, it } from 'vitest';
import { authRoleLabel, canSeeAnswers, canSeeView, SUPERVISOR_ONLY_VIEWS } from '../roleAccess';
import type { AuthRole } from '../../services/authClient';

const ALL_VIEWS = [
  'overview',
  'turbine',
  'maintenance',
  'workflow',
  'cost',
  'reports',
  'operations',
  'history',
  'scenario',
  'field',
  'faults',
  'tour',
  'settings',
];

describe('canSeeView', () => {
  it('只給主管的頁面是成本模型、報表、營運、故障模擬、情境庫', () => {
    expect([...SUPERVISOR_ONLY_VIEWS].sort()).toEqual(['cost', 'faults', 'operations', 'reports', 'scenario']);
  });

  it.each<AuthRole>(['supervisor', 'admin'])('%s 看得到全部頁面', role => {
    expect(ALL_VIEWS.filter(view => !canSeeView(view, role))).toEqual([]);
  });

  it.each<AuthRole>(['employee', 'leader', 'treasury'])('%s 看不到只給主管的頁面、其他都看得到', role => {
    expect(ALL_VIEWS.filter(view => !canSeeView(view, role)).sort()).toEqual([
      'cost',
      'faults',
      'operations',
      'reports',
      'scenario',
    ]);
  });

  it('沒有登入（不要求登入的伺服器）→ 照舊全部顯示', () => {
    expect(ALL_VIEWS.every(view => canSeeView(view, null))).toBe(true);
  });
});

describe('canSeeAnswers', () => {
  it.each<AuthRole>(['supervisor', 'admin'])('%s 看得到答案（故障情境、模擬器內部量）', role => {
    expect(canSeeAnswers(role)).toBe(true);
  });

  it.each<AuthRole>(['employee', 'leader', 'treasury'])('%s 看不到', role => {
    expect(canSeeAnswers(role)).toBe(false);
  });

  it('沒有登入（不要求登入的伺服器）→ 照舊看得到', () => {
    expect(canSeeAnswers(null)).toBe(true);
  });
});

describe('authRoleLabel', () => {
  it('中文名稱和簽核層級一致', () => {
    expect(authRoleLabel('employee', 'zh')).toBe('員工');
    expect(authRoleLabel('leader', 'zh')).toBe('組長');
    expect(authRoleLabel('supervisor', 'zh')).toBe('主管');
    expect(authRoleLabel('treasury', 'zh')).toBe('總務');
    expect(authRoleLabel('admin', 'zh')).toBe('管理員');
  });

  it('英文、不認得的角色原樣回傳', () => {
    expect(authRoleLabel('leader', 'en')).toBe('Leader');
    expect(authRoleLabel('owner', 'zh')).toBe('owner');
  });
});
