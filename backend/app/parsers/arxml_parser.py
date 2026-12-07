from typing import List, Dict, Any
from defusedxml import ElementTree as DET
from app.models.schemas import ARXMLComponent, RunnableEntity


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _child_text(elem, child_name: str, default: str = "") -> str:
    for child in elem:
        if _local_tag(child.tag) == child_name and child.text:
            return child.text.strip()
    return default


def _extract_ref_name(ref_text: str) -> str:
    if not ref_text:
        return ""
    return ref_text.strip().rstrip("/").split("/")[-1]


def parse_arxml_content(arxml_str: str) -> List[ARXMLComponent]:
    """
    Parses AUTOSAR ARXML specifications and extracts software components,
    ports, interfaces, runnables, and timing/data events directly from XML.
    """
    if not arxml_str or not arxml_str.strip():
        return []

    components: List[ARXMLComponent] = []
    try:
        root = DET.fromstring(arxml_str)
    except Exception:
        return []

    # First index Sender-Receiver & Client-Server interfaces across packages
    interfaces_by_name: Dict[str, Dict[str, Any]] = {}
    for elem in root.iter():
        tag = _local_tag(elem.tag)
        if tag in ("SENDER-RECEIVER-INTERFACE", "CLIENT-SERVER-INTERFACE", "NV-DATA-INTERFACE", "MODE-SWITCH-INTERFACE"):
            iface_name = _child_text(elem, "SHORT-NAME", "UnnamedInterface")
            data_elements = []
            for sub in elem.iter():
                if _local_tag(sub.tag) in ("VARIABLE-DATA-PROTOTYPE", "ARGUMENT-DATA-PROTOTYPE", "CLIENT-SERVER-OPERATION"):
                    sub_name = _child_text(sub, "SHORT-NAME")
                    if sub_name:
                        data_elements.append(sub_name)
            interfaces_by_name[iface_name] = {
                "name": iface_name,
                "kind": tag,
                "elements": data_elements,
            }

    swc_tags = {
        "APPLICATION-SW-COMPONENT-TYPE": "ApplicationSwComponent",
        "COMPOSITION-SW-COMPONENT-TYPE": "CompositionSwComponent",
        "SENSOR-ACTUATOR-SW-COMPONENT-TYPE": "SensorActuatorSwComponent",
        "SERVICE-SW-COMPONENT-TYPE": "ServiceSwComponent",
        "COMPLEX-DEVICE-DRIVER-SW-COMPONENT-TYPE": "ComplexDeviceDriverSwComponent",
    }

    for elem in root.iter():
        tag = _local_tag(elem.tag)
        if tag not in swc_tags:
            continue

        comp_name = _child_text(elem, "SHORT-NAME", "UnknownSWC")

        # Parse real P-PORT-PROTOTYPE & R-PORT-PROTOTYPE
        ports: List[Dict[str, Any]] = []
        comp_interfaces: List[Dict[str, Any]] = []
        seen_iface_names = set()

        for sub in elem.iter():
            stag = _local_tag(sub.tag)
            if stag in ("P-PORT-PROTOTYPE", "R-PORT-PROTOTYPE", "PR-PORT-PROTOTYPE"):
                port_name = _child_text(sub, "SHORT-NAME", "Port")
                tref = (
                    _child_text(sub, "PROVIDED-INTERFACE-TREF")
                    or _child_text(sub, "REQUIRED-INTERFACE-TREF")
                    or _child_text(sub, "PROVIDED-REQUIRED-INTERFACE-TREF")
                )
                iface_name = _extract_ref_name(tref) or "UnspecifiedInterface"
                port_type = "P-PORT" if stag.startswith("P-") else ("R-PORT" if stag.startswith("R-") else "PR-PORT")
                ports.append({
                    "name": port_name,
                    "type": port_type,
                    "interface": iface_name,
                })
                if iface_name in interfaces_by_name and iface_name not in seen_iface_names:
                    seen_iface_names.add(iface_name)
                    comp_interfaces.append(interfaces_by_name[iface_name])

        # Parse real RUNNABLE-ENTITY entries
        runnables: List[RunnableEntity] = []
        for sub in elem.iter():
            if _local_tag(sub.tag) == "RUNNABLE-ENTITY":
                r_name = _child_text(sub, "SHORT-NAME", "Runnable")
                r_symbol = _child_text(sub, "SYMBOL", r_name)
                r_interval_raw = _child_text(sub, "MINIMUM-START-INTERVAL", "0.01")
                r_concurrent_raw = _child_text(sub, "CAN-BE-INVOKED-CONCURRENTLY", "false")
                try:
                    min_interval = float(r_interval_raw)
                except ValueError:
                    min_interval = 0.01
                runnables.append(
                    RunnableEntity(
                        name=r_name,
                        can_be_concurrent=r_concurrent_raw.lower() == "true",
                        min_interval=min_interval,
                        symbol=r_symbol,
                    )
                )

        # Parse real TIMING-EVENT / DATA-RECEIVED-EVENT / INIT-EVENT / OPERATION-INVOKED-EVENT
        events: List[Dict[str, Any]] = []
        event_tags = {
            "TIMING-EVENT": "TimingEvent",
            "DATA-RECEIVED-EVENT": "DataReceivedEvent",
            "INIT-EVENT": "InitEvent",
            "OPERATION-INVOKED-EVENT": "OperationInvokedEvent",
            "BACKGROUND-EVENT": "BackgroundEvent",
        }
        for sub in elem.iter():
            stag = _local_tag(sub.tag)
            if stag in event_tags:
                ev_name = _child_text(sub, "SHORT-NAME", stag)
                period_raw = _child_text(sub, "PERIOD")
                target_ref = _extract_ref_name(_child_text(sub, "START-ON-EVENT-REF"))
                period_str = ""
                if period_raw:
                    try:
                        period_ms = round(float(period_raw) * 1000, 2)
                        period_str = f"{int(period_ms) if period_ms.is_integer() else period_ms}ms"
                    except ValueError:
                        period_str = period_raw
                events.append({
                    "name": ev_name,
                    "trigger": event_tags[stag],
                    "period": period_str or "event-driven",
                    "target_runnable": target_ref,
                })

        components.append(
            ARXMLComponent(
                short_name=comp_name,
                component_type=swc_tags[tag],
                ports=ports,
                runnables=runnables,
                events=events,
                interfaces=comp_interfaces,
            )
        )

    return components
