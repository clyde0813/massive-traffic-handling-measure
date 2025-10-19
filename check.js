import http from 'k6/http';
export default function() {
  http.get('http://192.168.0.207:7777/api/v1/hello');
}