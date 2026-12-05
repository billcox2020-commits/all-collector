const labels = {
  bunjang: '번개장터', fruitsfamily: '후르츠패밀리', personal: '개인 기록',
  for_sale: '판매 중', reserved: '예약', sold: '판매 완료', archive: '소장', unknown: '미확인',
  title: '제목', price: '가격', size: '사이즈', image: '이미지', description: '설명',
};

function escape(value) {
  return String(value).replace(/[&<>"']/g, character => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[character]);
}

export function renderDashboard(report) {
  const columns = ['for_sale', 'reserved', 'sold', 'archive', 'unknown'];
  const inventory = report.inventory.map(platform => `<tr>
    <th scope="row">${escape(labels[platform.platform] ?? platform.platform)}</th>
    <td>${escape(platform.snapshot ?? '날짜 없음')}</td><td>${platform.total}</td>
    ${columns.map(status => `<td>${platform.counts[status]}</td>`).join('')}
  </tr>`).join('');
  const review = report.inventory.map(platform => `<tr>
    <th scope="row">${escape(labels[platform.platform] ?? platform.platform)}</th>
    ${Object.values(platform.missing).map(count => `<td>${count}</td>`).join('')}
    <td>${platform.duplicateIds.length}</td><td>${platform.possibleDuplicates.length}</td>
  </tr>`).join('');
  const ig = report.instagram;
  const instagram = ig.status === 'not_requested'
    ? '<p>이번 보고서에서 계정을 조회하지 않았습니다.</p>'
    : ig.status === 'failed'
      ? `<p>계정 조회 실패. ${escape(ig.error)}</p>`
      : `<p>@${escape(ig.profile.username ?? '—')} · 팔로워 ${escape(ig.profile.followers_count ?? '—')}
        · 게시물 ${ig.mediaCount}건${ig.status === 'partial' ? ' (부분 조회)' : ''}</p>
        <p>상품 링크 매칭 ${ig.matches.filter(match => match.status === 'matched').length}건
        · 검토 ${ig.matches.filter(match => match.status === 'review').length}건
        · 미매칭 ${ig.matches.filter(match => match.status === 'unmatched').length}건</p>`;
  return `<!doctype html>
<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>ALL COLLECTOR 운영 현황</title>
<style>
:root{color-scheme:light;font:16px/1.65 system-ui,sans-serif;color:#232a21;background:#efefe8}
body{max-width:66rem;margin:auto;padding:clamp(1rem,5vw,4rem)}
header{border-bottom:3px solid #243c2d;padding-bottom:1rem}
h1,h2{line-height:1.2}h1{font-size:clamp(2rem,6vw,4rem);letter-spacing:-.04em;margin:.4em 0}
section{margin-block:1.5rem;padding:1.25rem;background:#fff;border:1px solid #cbd2c5}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;text-align:right;white-space:nowrap}
th:first-child{text-align:left}td,th{padding:.6rem;border-bottom:1px solid #d9dfd5}
p{margin-block:.5rem}small{color:#415545}
</style>
<header><h1>ALL COLLECTOR 운영 현황</h1><small>생성 시각 ${escape(report.generatedAt)}</small></header>
<main>
<section><h2>플랫폼별 재고 스냅샷</h2>
<div class="scroll"><table><thead><tr><th>플랫폼</th><th>기준일</th><th>전체</th>
${columns.map(status => `<th>${labels[status]}</th>`).join('')}</tr></thead><tbody>${inventory}</tbody></table></div>
<p>관리자 숨김 기록 ${report.hiddenByAdmin}건 · 판매 상태는 각 스냅샷 기준입니다.</p>
</section>
<section><h2>데이터 검토</h2>
<div class="scroll"><table><thead><tr><th>플랫폼</th>
${['title', 'price', 'size', 'image', 'description'].map(field => `<th>${labels[field]} 미기재</th>`).join('')}
<th>ID 중복</th><th>동일 제목 그룹</th></tr></thead><tbody>${review}</tbody></table></div>
</section>
<section><h2>Instagram</h2>${instagram}</section>
<section><h2>운영 업무</h2>
<p><a href="https://github.com/billcox2020-commits/all-collector/issues">업무, 오류 및 승인 대기</a></p>
<p><a href="https://github.com/billcox2020-commits/all-collector/actions">자동화 실행 기록</a></p>
</section>
</main></html>`;
}
