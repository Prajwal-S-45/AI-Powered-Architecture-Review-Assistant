import io
import json
import os
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.parsers.requirement_parser import extract_requirements_text, parse_requirements_text
from app.parsers.arxml_parser import parse_arxml_content
from app.parsers.diagram_parser import parse_architecture_diagram
from app.parsers.code_parser import parse_source_code


class TestParsers(unittest.TestCase):
    def test_requirement_parser_markdown_and_json(self):
        md = """
### REQ-101: Gateway Authentication
- **Category**: Security
- **Priority**: High
- **Description**: All telemetry frames must use TLS authentication and never hardcode secrets.
"""
        reqs = parse_requirements_text(md, source_file="reqs.md")
        self.assertEqual(len(reqs), 1)
        self.assertEqual(reqs[0].id, "REQ-101")
        self.assertEqual(reqs[0].constraints.get("auth_protocol"), "TLS")
        self.assertTrue(reqs[0].constraints.get("no_hardcoded_secrets"))

        js = json.dumps([{"id": "REQ-202", "description": "System shall respond within 25 ms."}])
        reqs_js = parse_requirements_text(js)
        self.assertEqual(len(reqs_js), 1)
        self.assertEqual(reqs_js[0].constraints.get("max_latency_ms"), 25)

    def test_requirement_parser_docx(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                "<w:body><w:p><w:r><w:t>REQ-301: Battery controller shall sample voltage at 200 Hz.</w:t></w:r></w:p></w:body>"
                "</w:document>",
            )
        text = extract_requirements_text("spec.docx", buf.getvalue())
        reqs = parse_requirements_text(text, source_file="spec.docx")
        self.assertEqual(len(reqs), 1)
        self.assertEqual(reqs[0].id, "REQ-301")
        self.assertEqual(reqs[0].constraints.get("sample_rate_hz"), 200)

    def test_arxml_parser_extracts_real_ports_events_and_interfaces(self):
        xml = """<?xml version="1.0" encoding="UTF-8"?>
<AUTOSAR xmlns="http://autosar.org/schema/r4.0">
  <AR-PACKAGES><AR-PACKAGE><ELEMENTS>
    <APPLICATION-SW-COMPONENT-TYPE>
      <SHORT-NAME>BatteryManagerSWC</SHORT-NAME>
      <PORTS>
        <P-PORT-PROTOTYPE>
          <SHORT-NAME>PpCellVoltage</SHORT-NAME>
          <PROVIDED-INTERFACE-TREF>/Pkg/IfVoltage</PROVIDED-INTERFACE-TREF>
        </P-PORT-PROTOTYPE>
      </PORTS>
      <INTERNAL-BEHAVIORS><SWC-INTERNAL-BEHAVIOR>
        <RUNNABLES>
          <RUNNABLE-ENTITY>
            <SHORT-NAME>MonitorCells</SHORT-NAME>
            <CAN-BE-INVOKED-CONCURRENTLY>true</CAN-BE-INVOKED-CONCURRENTLY>
            <MINIMUM-START-INTERVAL>0.02</MINIMUM-START-INTERVAL>
            <SYMBOL>Bms_MonitorCells_Runnable</SYMBOL>
          </RUNNABLE-ENTITY>
        </RUNNABLES>
        <EVENTS>
          <TIMING-EVENT>
            <SHORT-NAME>Te20msMonitor</SHORT-NAME>
            <PERIOD>0.02</PERIOD>
          </TIMING-EVENT>
        </EVENTS>
      </SWC-INTERNAL-BEHAVIOR></INTERNAL-BEHAVIORS>
    </APPLICATION-SW-COMPONENT-TYPE>
    <SENDER-RECEIVER-INTERFACE>
      <SHORT-NAME>IfVoltage</SHORT-NAME>
      <DATA-ELEMENTS><VARIABLE-DATA-PROTOTYPE><SHORT-NAME>PackVolts</SHORT-NAME></VARIABLE-DATA-PROTOTYPE></DATA-ELEMENTS>
    </SENDER-RECEIVER-INTERFACE>
  </ELEMENTS></AR-PACKAGE></AR-PACKAGES>
</AUTOSAR>"""
        comps = parse_arxml_content(xml)
        self.assertEqual(len(comps), 1)
        c = comps[0]
        self.assertEqual(c.short_name, "BatteryManagerSWC")
        self.assertEqual(c.ports[0]["name"], "PpCellVoltage")
        self.assertEqual(c.ports[0]["interface"], "IfVoltage")
        self.assertEqual(c.events[0]["name"], "Te20msMonitor")
        self.assertEqual(c.events[0]["period"], "20ms")
        self.assertEqual(c.interfaces[0]["elements"], ["PackVolts"])

    def test_diagram_parser_drawio_and_svg(self):
        drawio = """<mxfile><diagram><mxGraphModel><root>
          <mxCell id="0"/><mxCell id="1" parent="0"/>
          <mxCell id="n1" value="Sensor Node" vertex="1" parent="1"/>
          <mxCell id="n2" value="Brake ECU" vertex="1" parent="1"/>
          <mxCell id="e1" value="CAN-FD" edge="1" source="n1" target="n2" parent="1"/>
        </root></mxGraphModel></diagram></mxfile>"""
        topo = parse_architecture_diagram("system.drawio", drawio.encode("utf-8"))
        self.assertEqual(len(topo.ecus), 2)
        self.assertEqual(len(topo.connections), 1)
        self.assertEqual(topo.connections[0].protocol, "CAN-FD")

        svg = '<svg><g><text>Client App</text><text>API Gateway</text><text>Database</text></g></svg>'
        svg_topo = parse_architecture_diagram("arch.svg", svg.encode("utf-8"))
        self.assertEqual(len(svg_topo.ecus), 3)
        self.assertEqual(len(svg_topo.connections), 2)

    def test_code_parser_python_ast_and_c(self):
        py_code = """
import time
def process_items(items):
    for x in items:
        for y in items:
            pass
"""
        parsed = parse_source_code("worker.py", py_code)
        self.assertEqual(parsed["language"], "python")
        self.assertTrue(parsed["ast_parsed"])
        self.assertEqual(parsed["functions"][0]["name"], "process_items")
        self.assertEqual(parsed["functions"][0]["max_loop_depth"], 2)


if __name__ == "__main__":
    unittest.main()
