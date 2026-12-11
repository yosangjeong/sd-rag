# Document sources and licenses

Generated from `data/manifest.csv` by `data/scripts/fetch.py --sources`. Do not edit by hand.

## Licenses

- **US-PD-105**: Public domain - work of the U.S. Government (17 U.S.C. 105)
- **KR-CA-7**: Not protected - Korean Copyright Act Art. 7 (statutes, notices, court decisions)
- **KOGL-1**: Korea Open Government License Type 1 (attribution required)
- **MOLEG-EASYLAW**: Free use including commercial, source must be credited: 법제처 찾기쉬운 생활법령정보 (https://easylaw.go.kr/CSP/InfoCopyright.laf)

## Documents

The 70 corpus documents (`data/corpus/`), and 4 rows tagged `eval-truth`: structured editions that evaluation scripts use only as ground truth; they are not indexed.

| ID | Lang | Title | Source | Format | Tags | License |
|---|---|---|---|---|---|---|
| us-usc29-ch8 | en | [29 U.S.C. Chapter 8 - Fair Labor Standards Act](https://www.govinfo.gov/content/pkg/USCODE-2023-title29/pdf/USCODE-2023-title29-chap8.pdf) | govinfo (US Code 2023) | pdf | legal | US-PD-105 |
| us-usc29-ch28 | en | [29 U.S.C. Chapter 28 - Family and Medical Leave](https://www.govinfo.gov/content/pkg/USCODE-2023-title29/pdf/USCODE-2023-title29-chap28.pdf) | govinfo (US Code 2023) | pdf | legal | US-PD-105 |
| us-usc29-ch15 | en | [29 U.S.C. Chapter 15 - Occupational Safety and Health](https://www.govinfo.gov/content/pkg/USCODE-2023-title29/pdf/USCODE-2023-title29-chap15.pdf) | govinfo (US Code 2023) | pdf | legal | US-PD-105 |
| us-cfr29-516 | en | [29 CFR Part 516 - Records to Be Kept by Employers](https://www.govinfo.gov/content/pkg/CFR-2024-title29-vol3/pdf/CFR-2024-title29-vol3-part516.pdf) | govinfo (CFR 2024) | pdf | legal;table | US-PD-105 |
| us-cfr29-541 | en | [29 CFR Part 541 - Exemptions for Executive, Administrative, Professional Employees](https://www.govinfo.gov/content/pkg/CFR-2024-title29-vol3/pdf/CFR-2024-title29-vol3-part541.pdf) | govinfo (CFR 2024) | pdf | legal | US-PD-105 |
| us-cfr29-778 | en | [29 CFR Part 778 - Overtime Compensation](https://www.govinfo.gov/content/pkg/CFR-2024-title29-vol3/pdf/CFR-2024-title29-vol3-part778.pdf) | govinfo (CFR 2024) | pdf | legal | US-PD-105 |
| us-cfr29-785 | en | [29 CFR Part 785 - Hours Worked](https://www.govinfo.gov/content/pkg/CFR-2024-title29-vol3/pdf/CFR-2024-title29-vol3-part785.pdf) | govinfo (CFR 2024) | pdf | legal | US-PD-105 |
| us-cfr29-825 | en | [29 CFR Part 825 - The Family and Medical Leave Act of 1993](https://www.govinfo.gov/content/pkg/CFR-2024-title29-vol3/pdf/CFR-2024-title29-vol3-part825.pdf) | govinfo (CFR 2024) | pdf | legal | US-PD-105 |
| us-fr-1938-10-20 | en | [Federal Register Vol. 3 No. 205 (1938-10-20) - original Part 541 regulations](https://www.govinfo.gov/content/pkg/FR-1938-10-20/pdf/FR-1938-10-20.pdf) | govinfo (Federal Register) | pdf | legal;scan | US-PD-105 |
| us-fr-2026-20646 | en | [Minimum Wage for Federal Contracts Covered by EO 13658, Notice of Rate Change (2026-10-08)](https://www.govinfo.gov/content/pkg/FR-2026-10-08/pdf/2026-20646.pdf) | govinfo (Federal Register); synthetic scan (data/scripts/make_scans.py) | scan | legal;table;recent;scan | US-PD-105 |
| us-fr-2026-17726 | en | [Rescission of Coordinated Enforcement Regulations (2026-08-31)](https://www.govinfo.gov/content/pkg/FR-2026-08-31/pdf/2026-17726.pdf) | govinfo (Federal Register) | pdf | legal;recent | US-PD-105 |
| us-usc42-ch45 | en | [42 U.S.C. Chapter 45 - Fair Housing](https://www.govinfo.gov/content/pkg/USCODE-2023-title42/pdf/USCODE-2023-title42-chap45.pdf) | govinfo (US Code 2023) | pdf | legal;realestate | US-PD-105 |
| us-usc12-ch27 | en | [12 U.S.C. Chapter 27 - Real Estate Settlement Procedures](https://www.govinfo.gov/content/pkg/USCODE-2023-title12/pdf/USCODE-2023-title12-chap27.pdf) | govinfo (US Code 2023) | pdf | legal;realestate | US-PD-105 |
| us-cfr24-100 | en | [24 CFR Part 100 - Discriminatory Conduct Under the Fair Housing Act](https://www.govinfo.gov/content/pkg/CFR-2024-title24-vol1/pdf/CFR-2024-title24-vol1-part100.pdf) | govinfo (CFR 2024); synthetic scan (data/scripts/make_scans.py) | scan | legal;scan;realestate | US-PD-105 |
| us-cfr12-1024 | en | [12 CFR Part 1024 - Real Estate Settlement Procedures Act (Regulation X)](https://www.govinfo.gov/content/pkg/CFR-2024-title12-vol8/pdf/CFR-2024-title12-vol8-part1024.pdf) | govinfo (CFR 2024) | pdf | legal;table;realestate | US-PD-105 |
| us-cfr12-1024-truth | en | [12 CFR Part 1024 - Real Estate Settlement Procedures Act (Regulation X)](https://www.govinfo.gov/content/pkg/CFR-2024-title12-vol8/xml/CFR-2024-title12-vol8-part1024.xml) | govinfo (CFR 2024), XML edition of the same part - table extraction ground truth, not in the corpus | xml | legal;table;eval-truth;realestate | US-PD-105 |
| kr-labor-standards-law | ko | [근로기준법](https://www.law.go.kr/법령/근로기준법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21533호, 시행 2026-10-08; PDF 저장 (별표 포함) | pdf | legal;table;recent | KR-CA-7 |
| kr-labor-standards-dec | ko | [근로기준법 시행령](https://www.law.go.kr/법령/근로기준법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제35436호, 시행 2025-10-23; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합 | hwpx | legal;table | KR-CA-7 |
| kr-labor-standards-rul | ko | [근로기준법 시행규칙](https://www.law.go.kr/법령/근로기준법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제436호, 시행 2025-02-23; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table | KR-CA-7 |
| kr-minimum-wage-law | ko | [최저임금법](https://www.law.go.kr/법령/최저임금법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제17326호, 시행 2020-05-26; HWPX 저장 (별표 없음) | hwpx | legal | KR-CA-7 |
| kr-minimum-wage-dec | ko | [최저임금법 시행령](https://www.law.go.kr/법령/최저임금법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제29469호, 시행 2019-01-01; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table | KR-CA-7 |
| kr-minimum-wage-rul | ko | [최저임금법 시행규칙](https://www.law.go.kr/법령/최저임금법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제459호, 시행 2026-01-02; PDF 저장 (별표 포함); 합성 스캔 (data/scripts/make_scans.py) | scan | legal;table;recent;scan | KR-CA-7 |
| kr-equal-employment-law | ko | [남녀고용평등과 일ㆍ가정 양립 지원에 관한 법률](https://www.law.go.kr/법령/남녀고용평등과일ㆍ가정양립지원에관한법률) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21476호, 시행 2026-09-18; HWPX 저장 (별표 없음), DOCX 변환 | docx | legal;recent | KR-CA-7 |
| kr-equal-employment-dec | ko | [남녀고용평등과 일ㆍ가정 양립 지원에 관한 법률 시행령](https://www.law.go.kr/법령/남녀고용평등과일ㆍ가정양립지원에관한법률시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36589호, 시행 2026-09-18; PDF 저장 (별표 포함); 합성 스캔 (data/scripts/make_scans.py) | scan | legal;table;recent;scan | KR-CA-7 |
| kr-equal-employment-rul | ko | [남녀고용평등과 일ㆍ가정 양립 지원에 관한 법률 시행규칙](https://www.law.go.kr/법령/남녀고용평등과일ㆍ가정양립지원에관한법률시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제478호, 시행 2026-09-18; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합 | hwpx | legal;table;recent | KR-CA-7 |
| kr-retirement-benefit-law | ko | [근로자퇴직급여 보장법](https://www.law.go.kr/법령/근로자퇴직급여보장법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21475호, 시행 2026-09-18; PDF 저장 (별표 포함) | pdf | legal;recent | KR-CA-7 |
| kr-retirement-benefit-dec | ko | [근로자퇴직급여 보장법 시행령](https://www.law.go.kr/법령/근로자퇴직급여보장법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36220호, 시행 2026-03-24; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합 | hwpx | legal;table;recent | KR-CA-7 |
| kr-retirement-benefit-rul | ko | [근로자퇴직급여 보장법 시행규칙](https://www.law.go.kr/법령/근로자퇴직급여보장법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제359호, 시행 2022-07-12; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table | KR-CA-7 |
| kr-fixed-term-law | ko | [기간제 및 단시간근로자 보호 등에 관한 법률](https://www.law.go.kr/법령/기간제및단시간근로자보호등에관한법률) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제18177호, 시행 2021-05-18; HWPX 저장 (별표 없음) | hwpx | legal | KR-CA-7 |
| kr-fixed-term-dec | ko | [기간제 및 단시간근로자 보호 등에 관한 법률 시행령](https://www.law.go.kr/법령/기간제및단시간근로자보호등에관한법률시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제31611호, 시행 2021-04-08; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table | KR-CA-7 |
| kr-fixed-term-rul | ko | [기간제 및 단시간근로자 보호 등에 관한 법률 시행규칙](https://www.law.go.kr/법령/기간제및단시간근로자보호등에관한법률시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 노동부령 제277호, 시행 2007-07-01; PDF 저장 (별표 포함) | pdf | legal | KR-CA-7 |
| kr-dispatched-law | ko | [파견근로자 보호 등에 관한 법률](https://www.law.go.kr/법령/파견근로자보호등에관한법률) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21701호, 시행 2026-05-26; HWPX 저장 (별표 없음), DOCX 변환 | docx | legal;recent | KR-CA-7 |
| kr-dispatched-dec | ko | [파견근로자 보호 등에 관한 법률 시행령](https://www.law.go.kr/법령/파견근로자보호등에관한법률시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제35597호, 시행 2025-06-21; PDF 저장 (별표 포함) | pdf | legal | KR-CA-7 |
| kr-dispatched-rul | ko | [파견근로자 보호 등에 관한 법률 시행규칙](https://www.law.go.kr/법령/파견근로자보호등에관한법률시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제416호, 시행 2024-06-12; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합 | hwpx | legal;table | KR-CA-7 |
| kr-trade-union-law | ko | [노동조합 및 노동관계조정법](https://www.law.go.kr/법령/노동조합및노동관계조정법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21045호, 시행 2026-03-10; PDF 저장 (별표 포함) | pdf | legal;recent | KR-CA-7 |
| kr-trade-union-dec | ko | [노동조합 및 노동관계조정법 시행령](https://www.law.go.kr/법령/노동조합및노동관계조정법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36159호, 시행 2026-03-10; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합 | hwpx | legal;table;recent | KR-CA-7 |
| kr-trade-union-rul | ko | [노동조합 및 노동관계조정법 시행규칙](https://www.law.go.kr/법령/노동조합및노동관계조정법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제463호, 시행 2026-03-10; HWPX 저장 (별표 없음), DOCX 변환 | docx | legal;recent | KR-CA-7 |
| kr-occupational-safety-law | ko | [산업안전보건법](https://www.law.go.kr/법령/산업안전보건법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제22122호, 시행 2026-10-27; HWPX 저장 (별표 없음) | hwpx | legal;recent | KR-CA-7 |
| kr-occupational-safety-dec | ko | [산업안전보건법 시행령](https://www.law.go.kr/법령/산업안전보건법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36540호, 시행 2026-08-01; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table;recent | KR-CA-7 |
| kr-occupational-safety-rul | ko | [산업안전보건법 시행규칙](https://www.law.go.kr/법령/산업안전보건법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제477호, 시행 2026-08-01; PDF 저장 (별표 포함) | pdf | legal;table;recent | KR-CA-7 |
| kr-industrial-accident-law | ko | [산업재해보상보험법](https://www.law.go.kr/법령/산업재해보상보험법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21375호, 시행 2026-07-01; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table;recent | KR-CA-7 |
| kr-industrial-accident-dec | ko | [산업재해보상보험법 시행령](https://www.law.go.kr/법령/산업재해보상보험법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36473호, 시행 2026-07-01; PDF 저장 (별표 포함) | pdf | legal;table;recent | KR-CA-7 |
| kr-industrial-accident-rul | ko | [산업재해보상보험법 시행규칙](https://www.law.go.kr/법령/산업재해보상보험법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제461호, 시행 2026-02-02; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합 | hwpx | legal;table;recent | KR-CA-7 |
| kr-employment-insurance-law | ko | [고용보험법](https://www.law.go.kr/법령/고용보험법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21473호, 시행 2026-09-18; PDF 저장 (별표 포함) | pdf | legal;table;recent | KR-CA-7 |
| kr-employment-insurance-dec | ko | [고용보험법 시행령](https://www.law.go.kr/법령/고용보험법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36588호, 시행 2026-09-18; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합 | hwpx | legal;table;recent | KR-CA-7 |
| kr-employment-insurance-rul | ko | [고용보험법 시행규칙](https://www.law.go.kr/법령/고용보험법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제479호, 시행 2026-09-18; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table;recent | KR-CA-7 |
| kr-wage-claim-law | ko | [임금채권보장법](https://www.law.go.kr/법령/임금채권보장법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21376호, 시행 2026-08-20; HWPX 저장 (별표 없음) | hwpx | legal;recent | KR-CA-7 |
| kr-wage-claim-dec | ko | [임금채권보장법 시행령](https://www.law.go.kr/법령/임금채권보장법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36804호, 시행 2026-11-10; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table;recent | KR-CA-7 |
| kr-wage-claim-rul | ko | [임금채권보장법 시행규칙](https://www.law.go.kr/법령/임금채권보장법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제480호, 시행 2026-08-20; PDF 저장 (별표 포함); 합성 스캔 (data/scripts/make_scans.py) | scan | legal;recent;scan | KR-CA-7 |
| kr-worker-participation-law | ko | [근로자참여 및 협력증진에 관한 법률](https://www.law.go.kr/법령/근로자참여및협력증진에관한법률) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제18927호, 시행 2022-12-11; HWPX 저장 (별표 없음), DOCX 변환 | docx | legal | KR-CA-7 |
| kr-worker-participation-dec | ko | [근로자참여 및 협력증진에 관한 법률 시행령](https://www.law.go.kr/법령/근로자참여및협력증진에관한법률시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제32983호, 시행 2022-12-11; PDF 저장 (별표 포함) | pdf | legal;table | KR-CA-7 |
| kr-worker-participation-rul | ko | [근로자참여 및 협력증진에 관한 법률 시행규칙](https://www.law.go.kr/법령/근로자참여및협력증진에관한법률시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제381호, 시행 2023-06-08; HWPX 저장 (별표 없음) | hwpx | legal | KR-CA-7 |
| kr-employment-security-law | ko | [직업안정법](https://www.law.go.kr/법령/직업안정법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제20121호, 시행 2024-07-24; PDF 저장 (별표 포함) | pdf | legal | KR-CA-7 |
| kr-employment-security-dec | ko | [직업안정법 시행령](https://www.law.go.kr/법령/직업안정법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36220호, 시행 2026-03-24; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합 | hwpx | legal;table;recent | KR-CA-7 |
| kr-employment-security-rul | ko | [직업안정법 시행규칙](https://www.law.go.kr/법령/직업안정법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제416호, 시행 2024-06-12; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table | KR-CA-7 |
| kr-foreign-workers-law | ko | [외국인근로자의 고용 등에 관한 법률](https://www.law.go.kr/법령/외국인근로자의고용등에관한법률) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21065호, 시행 2025-10-01; HWPX 저장 (별표 없음) | hwpx | legal | KR-CA-7 |
| kr-foreign-workers-dec | ko | [외국인근로자의 고용 등에 관한 법률 시행령](https://www.law.go.kr/법령/외국인근로자의고용등에관한법률시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제32844호, 시행 2023-02-03; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table | KR-CA-7 |
| kr-foreign-workers-rul | ko | [외국인근로자의 고용 등에 관한 법률 시행규칙](https://www.law.go.kr/법령/외국인근로자의고용등에관한법률시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제442호, 시행 2025-06-02; PDF 저장 (별표 포함) | pdf | legal;table | KR-CA-7 |
| kr-brokerage-law | ko | [공인중개사법](https://www.law.go.kr/법령/공인중개사법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21409호, 시행 2026-08-28; PDF 저장 (별표 포함) | pdf | legal;recent;realestate | KR-CA-7 |
| kr-brokerage-dec | ko | [공인중개사법 시행령](https://www.law.go.kr/법령/공인중개사법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36590호, 시행 2026-08-28; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합 | hwpx | legal;table;recent;realestate | KR-CA-7 |
| kr-brokerage-rul | ko | [공인중개사법 시행규칙](https://www.law.go.kr/법령/공인중개사법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 국토교통부령 제1611호, 시행 2026-08-28; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table;recent;realestate | KR-CA-7 |
| kr-real-estate-transaction-law | ko | [부동산 거래신고 등에 관한 법률](https://www.law.go.kr/법령/부동산거래신고등에관한법률) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제20194호, 시행 2024-05-17; HWPX 저장 (별표 없음) | hwpx | legal;realestate | KR-CA-7 |
| kr-real-estate-transaction-dec | ko | [부동산 거래신고 등에 관한 법률 시행령](https://www.law.go.kr/법령/부동산거래신고등에관한법률시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36740호, 시행 2026-10-01; HWPX 저장 (zip), 별표 HWP->HWPX 변환 후 병합, DOCX 변환 | docx | legal;table;recent;realestate | KR-CA-7 |
| kr-real-estate-transaction-rul | ko | [부동산 거래신고 등에 관한 법률 시행규칙](https://www.law.go.kr/법령/부동산거래신고등에관한법률시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 국토교통부령 제1557호, 시행 2026-02-10; PDF 저장 (별표 포함); 합성 스캔 (data/scripts/make_scans.py) | scan | legal;recent;scan;realestate | KR-CA-7 |
| kr-real-estate-price-law | ko | [부동산 가격공시에 관한 법률](https://www.law.go.kr/법령/부동산가격공시에관한법률) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제17459호, 시행 2020-12-10; HWPX 저장 (별표 없음), DOCX 변환 | docx | legal;realestate | KR-CA-7 |
| kr-real-estate-price-dec | ko | [부동산 가격공시에 관한 법률 시행령](https://www.law.go.kr/법령/부동산가격공시에관한법률시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제35947호, 시행 2026-01-02; PDF 저장 (별표 포함) | pdf | legal;recent;realestate | KR-CA-7 |
| kr-real-estate-price-rul | ko | [부동산 가격공시에 관한 법률 시행규칙](https://www.law.go.kr/법령/부동산가격공시에관한법률시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 국토교통부령 제1118호, 시행 2022-03-30; HWPX 저장 (별표 없음) | hwpx | legal;realestate | KR-CA-7 |
| kr-housing-lease-law | ko | [주택임대차보호법](https://www.law.go.kr/법령/주택임대차보호법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21065호, 시행 2026-01-02; HWPX 저장 (별표 없음) | hwpx | legal;recent;realestate | KR-CA-7 |
| kr-housing-lease-dec | ko | [주택임대차보호법 시행령](https://www.law.go.kr/법령/주택임대차보호법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36423호, 시행 2026-07-01; PDF 저장 (별표 포함) | pdf | legal;table;recent;realestate | KR-CA-7 |
| kr-commercial-lease-law | ko | [상가건물 임대차보호법](https://www.law.go.kr/법령/상가건물임대차보호법) | 국가법령정보센터 (law.go.kr), 현행 법령 - 법률 제21083호, 시행 2026-05-12; HWPX 저장 (별표 없음), DOCX 변환 | docx | legal;recent;realestate | KR-CA-7 |
| kr-commercial-lease-dec | ko | [상가건물 임대차보호법 시행령](https://www.law.go.kr/법령/상가건물임대차보호법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36423호, 시행 2026-07-01; PDF 저장 (별표 포함); 합성 스캔 (data/scripts/make_scans.py) | scan | legal;table;recent;scan;realestate | KR-CA-7 |
| kr-occupational-safety-rul-truth | ko | [산업안전보건법 시행규칙](https://www.law.go.kr/법령/산업안전보건법시행규칙) | 국가법령정보센터 (law.go.kr), 현행 법령 - 고용노동부령 제477호, 시행 2026-08-01; HWPX 저장 (zip) - 표 추출 평가 정답용, 코퍼스 제외 | hwpx | legal;table;eval-truth | KR-CA-7 |
| kr-industrial-accident-dec-truth | ko | [산업재해보상보험법 시행령](https://www.law.go.kr/법령/산업재해보상보험법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36473호, 시행 2026-07-01; HWPX 저장 (zip) - 표 추출 평가 정답용, 코퍼스 제외 | hwpx | legal;table;eval-truth | KR-CA-7 |
| kr-housing-lease-dec-truth | ko | [주택임대차보호법 시행령](https://www.law.go.kr/법령/주택임대차보호법시행령) | 국가법령정보센터 (law.go.kr), 현행 법령 - 대통령령 제36423호, 시행 2026-07-01; HWPX 저장 (zip) - 표 추출 평가 정답용, 코퍼스 제외 | hwpx | legal;table;eval-truth;realestate | KR-CA-7 |

## Evaluation questions

Real questions in `data/eval/labor_real_candidates.csv` (question titles only, no answers) are quoted from:

- 출처: 법제처 찾기쉬운 생활법령정보, 백문백답 (easylaw.go.kr) - MOLEG-EASYLAW
- U.S. Department of Labor, Wage and Hour Division: FMLA and FLSA FAQs (dol.gov) - US-PD-105

Real-estate real questions in `data/eval/realestate_real_candidates.csv` (titles only):

- 출처: 법제처 찾기쉬운 생활법령정보, 백문백답 - 부동산/임대차 (easylaw.go.kr) - MOLEG-EASYLAW
- Consumer Financial Protection Bureau: RESPA FAQs and Mortgage Servicing FAQs (2021) (consumerfinance.gov) - US-PD-105
- HUD and DOJ: Joint Statement, Reasonable Modifications under the Fair Housing Act (2008) (justice.gov) - US-PD-105

Development-record real questions (`data/eval/mixed_real_dev2.jsonl`, `mixed_real_dev2_unanswerable.json`), questions only:

- 출처: 법제처 찾기쉬운 생활법령정보, 백문백답 - 부동산 경매, 이사, 전세사기 피해자 지원, 배달앱종사자, 가사근로자, 고령자 고용, 요양보호사 and labor / lease questions of business and welfare topics (easylaw.go.kr) - MOLEG-EASYLAW
- HUD and DOJ: Joint Statement, Reasonable Accommodations under the Fair Housing Act (2004) (justice.gov) - US-PD-105

Test-set real questions (`data/eval/mixed_real_test.jsonl`, `mixed_real_test_unanswerable.jsonl`; 102 candidates in `mixed_real_test_candidates.csv`, with each row's URL and license), questions only:

- 법제처 찾기쉬운 생활법령정보, 생활법령 Q&A (www.easylaw.go.kr) - MOLEG-EASYLAW: 26
- Consumer Financial Protection Bureau, Ask CFPB (mortgages) (www.consumerfinance.gov) - US-PD-105: 19
- HUD and DOJ, Joint Statement: Accessibility (Design and Construction) Requirements for Covered Multifamily Dwellings (2013) (www.justice.gov) - US-PD-105: 12
- U.S. DOL Wage and Hour Division, Fact Sheet #70: FAQ Regarding Furloughs and Other Reductions in Pay and Hours Worked Issues (www.dol.gov) - US-PD-105: 8
- HUD and DOJ, Joint Statement: State and Local Land Use Laws and Practices and the Application of the Fair Housing Act (2016) (www.justice.gov) - US-PD-105: 8
- U.S. DOL Wage and Hour Division, Questions and Answers About the Minimum Wage (www.dol.gov) - US-PD-105: 6
- U.S. OSHA, Frequently Asked Questions (www.osha.gov) - US-PD-105: 6
- U.S. DOL Wage and Hour Division, FAQ: Pumping Breast Milk at Work (www.dol.gov) - US-PD-105: 5
- U.S. DOL Wage and Hour Division, FAQ: Complaints and the Investigation Process (www.dol.gov) - US-PD-105: 5
- U.S. DOL Wage and Hour Division, FAQ About the Revisions to the Family and Medical Leave Act (www.dol.gov) - US-PD-105: 4
- U.S. OSHA, State Plans - Frequently Asked Questions (www.osha.gov) - US-PD-105: 3

Documents uploaded for `data/eval/unseen.jsonl` and `similar.jsonl` (not committed; each file's URL in `unseen_docs.json`, `similar_docs.json`):

- 대한민국 정책브리핑 (www.korea.kr) press releases, incl. the 35 latest of 고용노동부 - KOGL type 1 (공공누리 제1유형, 출처표시)
- NIST Cybersecurity Framework 2.0; IRS Publication 15 (Circular E) - US-PD-105

Generated questions are written by a model from the corpus above; see `data/eval/README.md`.
