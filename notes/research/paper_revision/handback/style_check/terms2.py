import re,sys,glob,os
sys.path.insert(0,os.path.dirname(__file__))
from texprose import strip_comments
terms=[("잔차",r"잔차"),("기반 정책",r"기반 정책|\\Lz"),("시나리오",r"시나리오"),("팔",r"(?<![가-힣])팔(?![가-힣])|팔[은이을의과로에도만]"),("학습 팔",r"학습 팔"),("규칙 팔",r"규칙 팔"),("규칙 기준선",r"규칙 기준선"),("규칙 유도",r"규칙 유도"),("기준선(단독)",r"(?<!규칙 )기준선"),("등속 통과",r"등속 통과"),("바람 인지",r"바람 인지"),("횡 조향",r"횡 조향"),("근접 저속 낙하",r"근접 저속"),("정지 후 낙하",r"정지 후"),("PX4 (낙하 기능의) 재현",r"PX4 (낙하 기능의 )?재현"),("동결",r"동결"),("플랜트",r"플랜트"),("교차 주입",r"교차 주입"),("주입 경로",r"주입 경로"),("관측 경로",r"관측 경로"),("낙하 판정 경로",r"낙하 판정 경로"),("재표집",r"재표집"),("바람 추정기",r"바람 추정기"),("동기 표본",r"동기 표본"),("표준 표본",r"표준 표본"),("선택용/확인용 평가 집합",r"선택용|확인용|\\Esel|\\Econf"),("모델 선택용 seed",r"모델 선택용"),("적합 seed",r"적합 seed"),("단독 비행",r"단독 비행"),("자체 보정",r"자체 보정"),("표류",r"표류"),("배달률",r"배달률"),("외란 세기",r"외란 세기"),("누적 평균",r"누적 평균"),("미세조정",r"미세조정"),("비쌍",r"비쌍"),("쌍 비교",r"쌍 비교")]
root=sys.argv[1]
files=sorted(glob.glob(root+"/sections/*.tex"))
names=[os.path.basename(f)[:2] for f in files]
data={}
for f in files:
    t=strip_comments(open(f).read())
    for k,rx in terms: data.setdefault(k,[]).append(len(re.findall(rx,t)))
print("| 용어 | "+" | ".join(names)+" | 계 |")
print("|"+"---|"*(len(names)+2))
for k,_ in terms:
    v=data[k]; print(f"| {k} | "+" | ".join(str(x) if x else "·" for x in v)+f" | {sum(v)} |")
