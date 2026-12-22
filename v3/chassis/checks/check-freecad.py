"""Is FreeCAD's RPC actually usable? Run: python chassis/checks/check-freecad.py

Checks three things that fail separately:
  1. the port is open
  2. ping answers                  -- does NOT touch the GUI thread, proves little
  3. create_document completes     -- a real GUI-thread operation, this is the test

Deliberately does NOT call execute_code. On FreeCAD 1.1.3 with this addon,
an execute_code that does real document work hangs forever AND wedges the
whole RPC server, so a health check that used it would break what it measures.
See CLAUDE.md -> Diagnosing a FreeCAD hang.
"""
import socket, sys, time, xmlrpc.client

URL, PORT = "http://127.0.0.1:9875", 9875

def port_open():
    s = socket.socket(); s.settimeout(2)
    try:
        s.connect(("127.0.0.1", PORT)); return True
    except OSError:
        return False
    finally:
        s.close()

print("1. port %d listening ......... %s" % (PORT, "YES" if port_open() else "NO"))
if not port_open():
    print("\n=> RPC SERVER IS STOPPED.")
    sys.exit(0)

socket.setdefaulttimeout(12)
srv = xmlrpc.client.ServerProxy(URL, allow_none=True)

t = time.time()
try:
    print("2. ping (no GUI thread) ..... %s   %.1fs" % (srv.ping(), time.time() - t))
except Exception:
    print("2. ping ..................... HUNG")
    print("\n=> SERVER IS WEDGED. File -> Exit, relaunch, start the RPC server.")
    sys.exit(1)

name = "_rpc_healthcheck_%d" % int(time.time() % 100000)
t = time.time()
try:
    srv.create_document(name)
    print("3. create_document (GUI) .... OK      %.1fs" % (time.time() - t))
    print("\n=> USABLE. Build with the typed tools (create_object / edit_object).")
    print("   Leftover document '%s' - close it without saving." % name)
except Exception as e:
    print("3. create_document (GUI) .... HUNG    %.1fs  (%s)" % (time.time() - t, type(e).__name__))
    print("\n=> SERVER ANSWERS BUT THE GUI THREAD IS DEAD.")
    print("   File -> Exit (never Task Manager), relaunch, Ctrl+N, then start the server.")
