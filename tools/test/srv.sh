curl -s -o /dev/null --max-time 3 http://localhost:8765/test.html || { (cd /home/claude/rc && setsid nohup python3 -m http.server 8765 >/tmp/hs.log 2>&1 &); sleep 1; }
