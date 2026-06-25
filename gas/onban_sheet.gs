/**
 * onban_sheet.gs — 주문자 정보 Google Sheets 등록 (설계서 §2.2)
 * 고객 단말이 직접 POST 호출 → 시트에 주문자 행 추가 (통계/재방문 분석용)
 * 스크립트 속성: SHEET_ID (대상 스프레드시트 ID)
 */
function doPost(e) {
  try {
    var d = JSON.parse(e.postData.contents);
    var sheetId = PropertiesService.getScriptProperties().getProperty('SHEET_ID');
    var sh = SpreadsheetApp.openById(sheetId).getSheetByName('customers')
          || SpreadsheetApp.openById(sheetId).insertSheet('customers');
    if (sh.getLastRow() === 0) {
      sh.appendRow(['등록시각', '주문일', '성함', '연락처', '주소', '수령방법']);
    }
    var now = Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyy-MM-dd HH:mm:ss');
    sh.appendRow([now, d.date || '', d.name || '', d.phone || '', d.addr || '', d.memo || '']);
    return json({ success: true });
  } catch (err) {
    return json({ success: false, error: String(err) });
  }
}
function json(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
