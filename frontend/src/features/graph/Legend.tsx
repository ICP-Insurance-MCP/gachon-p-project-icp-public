export default function Legend({ arrows }: { arrows: boolean }) {
  return (
    <div className="legend">
      <span><i className="위험" />위험</span><span><i className="주의" />주의</span><span><i />정상</span>
      <span><i className="ln" />반복 관계</span>
      {arrows && <span>화살표: 피보험자 → 피해자</span>}
      <span className="push">점 클릭: 해당 차주 조회 · 선 클릭: 공통 사고 · 끌어서 이동 · 휠로 확대</span>
    </div>
  );
}
