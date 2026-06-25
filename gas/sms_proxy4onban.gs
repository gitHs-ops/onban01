/**
 * sms_proxy4onban.gs — 온반 알림톡/SMS 발송 프록시 (설계서 §3.5, §5.3)
 * 고객/관리자 단말이 직접 POST 호출 → Solapi REST API (HMAC-SHA256 서명)
 * 배포: Apps Script → 배포 → 새 배포 → 웹앱 → 액세스: 전체. URL을 관리자 설정(gasSmsUrl)에 입력.
 *
 * 스크립트 속성(파일 > 프로젝트 설정 > 스크립트 속성)에 등록:
 *   SOLAPI_API_KEY, SOLAPI_API_SECRET, SENDER (발신번호), PFID
 */
var PFID = 'KA01PF2604200643463721Nt5zowB1yk';
var TEMPLATES = {
  order_received: 'KA01TP260522043036061jyoL3rs2iVT', // 주문 접수(고객)
  reorder:        'KA01TP260522215451814ICITJ2ltD6g', // 재주문 접수
  cancelled:      'KA01TP2605220434459714HrsH0pRr0l', // 주문 취소
  admin_reply:    'KA01TP260529154902220c1zr7XODUTj', // 관리자 답변
};

function doPost(e) {
  try {
    var body = JSON.parse(e.postData.contents);
    var res = sendMessage(body);
    return json({ success: true, result: res });
  } catch (err) {
    return json({ success: false, error: String(err) });
  }
}

function sendMessage(body) {
  var P = PropertiesService.getScriptProperties();
  var apiKey = P.getProperty('SOLAPI_API_KEY');
  var apiSecret = P.getProperty('SOLAPI_API_SECRET');
  var sender = P.getProperty('SENDER');

  var templateId = resolveTemplate(body.template);
  var text = buildText(body);

  var message = {
    to: onlyDigits(body.to),
    from: sender,
    text: text,
  };
  if (templateId && body.template !== 'sms') {
    // 알림톡 (실패 시 Solapi 설정상 SMS 폴백)
    message.type = 'ATA';
    message.kakaoOptions = { pfId: PFID, templateId: templateId, disableSms: false };
  } else {
    message.type = 'SMS';
  }

  return solapiSend(apiKey, apiSecret, [message]);
}

function resolveTemplate(t) {
  if (t === 'admin_reply') return TEMPLATES.admin_reply;
  if (t === 'status_cancelled') return TEMPLATES.cancelled;
  if (t === 'order_received') return TEMPLATES.order_received;
  if (t === 'reorder') return TEMPLATES.reorder;
  return ''; // 그 외 상태(confirmed/delivered)는 SMS 텍스트로
}

function buildText(b) {
  var name = b.name || '고객';
  switch (b.template) {
    case 'order_received': return '[온반] ' + name + '님, 주문이 접수되었습니다. 입금 확인 후 확정됩니다.';
    case 'reorder':        return '[온반] ' + name + '님, 재주문이 접수되었습니다.';
    case 'status_confirmed': return '[온반] ' + name + '님, 주문이 배송확정되었습니다.';
    case 'status_delivered': return '[온반] ' + name + '님, 배송이 완료되었습니다. 맛있게 드세요!';
    case 'status_cancelled': return '[온반] ' + name + '님, 주문이 취소되었습니다.';
    case 'admin_reply':    return '[온반] ' + name + '님께 답변: ' + (b.reply || '');
    default:               return '[온반] ' + name + '님 알림';
  }
}

/* Solapi REST (HMAC-SHA256 서명) */
function solapiSend(apiKey, apiSecret, messages) {
  var date = new Date().toISOString();
  var salt = Utilities.getUuid().replace(/-/g, '');
  var sigBytes = Utilities.computeHmacSha256Signature(date + salt, apiSecret);
  var signature = sigBytes.map(function (b) {
    var v = (b < 0 ? b + 256 : b).toString(16); return v.length === 1 ? '0' + v : v;
  }).join('');
  var auth = 'HMAC-SHA256 apiKey=' + apiKey + ', date=' + date + ', salt=' + salt + ', signature=' + signature;

  var resp = UrlFetchApp.fetch('https://api.solapi.com/messages/v4/send-many', {
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: auth },
    payload: JSON.stringify({ messages: messages }),
    muteHttpExceptions: true,
  });
  return JSON.parse(resp.getContentText());
}

function onlyDigits(s) { return String(s || '').replace(/[^0-9]/g, ''); }
function json(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
