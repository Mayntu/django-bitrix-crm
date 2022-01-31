// добавляем sessionid в header для всех запросов
let xsessionid = JSON.parse(document.getElementById('xsessionid').textContent);

XMLHttpRequest.prototype.open = (function(open) {
    return function(method,url,async) {
        open.apply(this,arguments);
        this.setRequestHeader('X-SessionID', xsessionid);
    };
})(XMLHttpRequest.prototype.open);
