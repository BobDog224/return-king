# -*- coding: utf-8 -*-
"""story-1004 override audit: diff base tables vs story-1004 override tables (Round 126)."""
import sys, os, json
sys.path.insert(0, 'analysis')
import pbin_rows as R

os.chdir(r"D:\Codes\重返帝国测试服")

PAIRS = [
    ('CityBuildingLevelUpConfData.pbin', 'CityBuildingLevelUpConfData_merge.pbin', 'merge'),
    ('CityBuildingBasicConfData.pbin', 'CityBuildingBasicConfData_merge.pbin', 'merge'),
    ('MonsterUnitConf.pbin', 'MonsterUnitConf_merge.pbin', 'merge'),
    ('HeroLvConfigData.pbin', 'HeroLvConfigData_merge.pbin', 'merge'),
    ('MilestoneItemConfData.pbin', 'MilestoneItemConfData_merge.pbin', 'merge'),
    ('CombatHeroSkillConf_24.pbin', 'CombatHeroSkillConf_24_merge.pbin', 'merge'),
    ('HeroRecommend_1.pbin', 'HeroRecommend_1_merge.pbin', 'merge'),
    ('RewardConfData_3.pbin', 'RewardConfData_3_merge.pbin', 'merge'),
    ('MonsterHurtRewardGroupConfData.pbin', 'MonsterHurtRewardGroupConfData_merge.pbin', 'merge'),
    ('HeroLotteryPreview.pbin', 'HeroLotteryPreview_replace.pbin', 'replace'),
    ('HeroRecruitGeneralPool.pbin', 'HeroRecruitGeneralPool_replace.pbin', 'replace'),
    ('HeroRecruitGeneralConfig.pbin', 'HeroRecruitGeneralConfig_replace.pbin', 'replace'),
    ('HeroRecruitMiscConf.pbin', 'HeroRecruitMiscConf_replace.pbin', 'replace'),
    ('HeroRecruitTotalPool_1.pbin', 'HeroRecruitTotalPool_1_replace.pbin', 'replace'),
    ('BaseHeroRecruitPool.pbin', 'BaseHeroRecruitPool_replace.pbin', 'replace'),
    ('HeroOpenConf.pbin', 'HeroOpenConf_replace.pbin', 'replace'),
    ('GeneralRecruitController_1.pbin', 'GeneralRecruitController_1_replace.pbin', 'replace'),
    ('BuildingPowerConf.pbin', 'BuildingPowerConf_replace.pbin', 'replace'),
    ('InnerResourceLandConfData.pbin', 'InnerResourceLandConfData_replace.pbin', 'replace'),
    ('RecruitPoolPackageConfig.pbin', 'RecruitPoolPackageConfig_replace.pbin', 'replace'),
]

def short(v, n=48):
    s = str(v)
    if isinstance(v, (bytes, bytearray)):
        s = v.hex()
    return s[:n] + ('…' if len(s) > n else '')

def key_of(r):
    for k in (1,):
        if k in r:
            return r[k]
    return None

print('=== story-1004 override audit (base=analysis/base1004, override=analysis/story1004) ===')
for b, o, kind in PAIRS:
    pb = 'analysis/base1004/' + b
    po = 'analysis/story1004/' + o
    try:
        _, rb = R.load(pb)
    except Exception as e:
        rb = None
    try:
        _, ro = R.load(po)
    except Exception as e:
        ro = None
    print('\n## %s (%s) vs %s' % (b, 'base', o))
    if rb is None or ro is None:
        print('  base/ov load error:', rb is None, ro is None)
        continue
    print('  rows base=%d override=%d' % (len(rb), len(ro)))
    if kind == 'merge':
        bm = {key_of(r): r for r in rb}
        om = {key_of(r): r for r in ro}
        only_ov = [k for k in om if k not in bm]
        ch_rows = 0
        fcount = {}
        examples = []
        for k, r in om.items():
            base = bm.get(k)
            if base is None:
                continue
            diff = []
            for f, v in r.items():
                if f not in base or base[f] != v:
                    diff.append(f)
                    fcount[f] = fcount.get(f, 0) + 1
                    if len(examples) < 8:
                        examples.append((k, f, short(base.get(f)), short(v)))
            if diff:
                ch_rows += 1
        print('  kind=merge: override keys=%d (new keys=%d); changed rows=%d; field-change counts=%s'
              % (len(om), len(only_ov), ch_rows, dict(sorted(fcount.items(), key=lambda x: -x[1]))))
        for ex in examples:
            print('    ex id=%s f=%s: %s -> %s' % ex)
        if only_ov:
            print('    new ids (first 10):', only_ov[:10])
    else:
        bm = {key_of(r): r for r in rb}
        om = {key_of(r): r for r in ro}
        added = [k for k in om if k not in bm]
        removed = [k for k in bm if k not in om]
        fcount = {}
        ch_rows = 0
        examples = []
        for k, r in om.items():
            base = bm.get(k)
            if base is None:
                continue
            diff = []
            for f in set(r) | set(base):
                if r.get(f) != base.get(f):
                    diff.append(f)
                    fcount[f] = fcount.get(f, 0) + 1
                    if len(examples) < 8:
                        examples.append((k, f, short(base.get(f)), short(r.get(f))))
            if diff:
                ch_rows += 1
        print('  kind=replace: added=%d removed=%d changed_rows=%d; field-change counts=%s'
              % (len(added), len(removed), ch_rows, dict(sorted(fcount.items(), key=lambda x: -x[1]))))
        for ex in examples:
            print('    ex id=%s f=%s: %s -> %s' % ex)
        if added[:8]:
            print('    added ids (first 8):', added[:8])
        if removed[:8]:
            print('    removed ids (first 8):', removed[:8])
