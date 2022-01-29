// добавляем sessionid в header для всех запросов
let xsessionid = '{{ request.session.session_key }}';

XMLHttpRequest.prototype.open = (function(open) {
    return function(method,url,async) {
        open.apply(this,arguments);
        this.setRequestHeader('X-SessionID', xsessionid);
    };
})(XMLHttpRequest.prototype.open);
