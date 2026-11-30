"""Tiny writer for Unreal Blueprint clipboard text (T3D).

Build nodes with pins, link pins by (node, pin name), then dump() gives text that
pastes into a Blueprint graph with Ctrl+V. Unreal rebuilds each node's pins from the
real function on paste, so only the pins that carry links or default values matter.
"""
import hashlib

ENGINE = "/Script/CoreUObject.Class'/Script/Engine.{}'"
STRUCT = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.{}'"


def _cls(owner):
    """'Actor' -> Engine class path; '/Script/UMG.WidgetBlueprintLibrary' -> that module's class."""
    if owner.startswith("/Script/"):
        return f"/Script/CoreUObject.Class'{owner}'"
    return ENGINE.format(owner)


def _guid(seed):
    return hashlib.md5(seed.encode()).hexdigest().upper()


class Pin:
    def __init__(self, node, name, out=False, cat="exec", sub="", obj=None,
                 array=False, default=None, default_object=None, friendly=None):
        self.node, self.name, self.out = node, name, out
        self.cat, self.sub, self.obj, self.array = cat, sub, obj, array
        self.default, self.default_object, self.friendly = default, default_object, friendly
        self.id = _guid(f"{node.name}.{name}")
        self.links = []

    def text(self):
        p = [f"PinId={self.id}", f'PinName="{self.name}"']
        if self.friendly:
            p.append(f'PinFriendlyName=NSLOCTEXT("K2Node", "{self.friendly}", "{self.friendly}")')
        if self.out:
            p.append('Direction="EGPD_Output"')
        p.append(f'PinType.PinCategory="{self.cat}"')
        p.append(f'PinType.PinSubCategory="{self.sub}"')
        p.append(f'PinType.PinSubCategoryObject={chr(34) + self.obj + chr(34) if self.obj else "None"}')
        p.append("PinType.PinSubCategoryMemberReference=()")
        p.append("PinType.PinValueType=()")
        p.append(f"PinType.ContainerType={'Array' if self.array else 'None'}")
        p += ["PinType.bIsReference=False", "PinType.bIsConst=False", "PinType.bIsWeakPointer=False",
              "PinType.bIsUObjectWrapper=False", "PinType.bSerializeAsSinglePrecisionFloat=False"]
        if self.default is not None:
            p.append(f'DefaultValue="{self.default}"')
        if self.default_object:
            p.append(f'DefaultObject="{self.default_object}"')
        if self.links:
            p.append("LinkedTo=(" + "".join(f"{q.node.name} {q.id}," for q in self.links) + ")")
        p += ["PersistentGuid=00000000000000000000000000000000", "bHidden=False", "bNotConnectable=False",
              "bDefaultValueIsReadOnly=False", "bDefaultValueIsIgnored=False", "bAdvancedView=False",
              "bOrphanedPin=False"]
        return "   CustomProperties Pin (" + ",".join(p) + ",)"


class Node:
    def __init__(self, graph, cls, name, x, y, props=()):
        self.graph, self.cls, self.name, self.x, self.y = graph, cls, name, x, y
        self.props = list(props)
        self.pins = {}
        graph.nodes.append(self)

    def pin(self, name, **kw):
        self.pins[name] = Pin(self, name, **kw)
        return self

    def __getitem__(self, name):
        return self.pins[name]

    def text(self):
        lines = [f'Begin Object Class={self.cls} Name="{self.name}"']
        lines += [f"   {p}" for p in self.props]
        lines += [f"   NodePosX={self.x}", f"   NodePosY={self.y}", f"   NodeGuid={_guid(self.name)}"]
        lines += [p.text() for p in self.pins.values()]
        lines.append("End Object")
        return "\r\n".join(lines)


class Graph:
    def __init__(self, prefix):
        self.prefix, self.nodes = prefix, []

    def _n(self, kind, tag):
        return f"K2Node_{kind}_{self.prefix}{tag}"

    # ---- node helpers -------------------------------------------------------
    def comment(self, tag, x, y, w, h, text):
        n = Node(self, "/Script/UnrealEd.EdGraphNode_Comment", f"EdGraphNode_Comment_{self.prefix}{tag}", x, y,
                 [f"NodeWidth={w}", f"NodeHeight={h}", f'NodeComment="{text}"'])
        return n

    def input_key(self, tag, key, x, y):
        n = Node(self, "/Script/BlueprintGraph.K2Node_InputKey", self._n("InputKey", tag), x, y, [f"InputKey={key}"])
        return n.pin("Pressed", out=True).pin("Released", out=True)

    def event(self, tag, owner, member, x, y, outs=()):
        n = Node(self, "/Script/BlueprintGraph.K2Node_Event", self._n("Event", tag), x, y,
                 [f'EventReference=(MemberParent="{ENGINE.format(owner)}",MemberName="{member}")',
                  "bOverrideFunction=True"])
        n.pin("then", out=True)
        for o in outs:
            name, cat, sub = o[:3]
            kw = {"obj": o[3]} if len(o) > 3 else {}
            n.pin(name, out=True, cat=cat, sub=sub, **kw)
        return n

    def branch(self, tag, x, y):
        n = Node(self, "/Script/BlueprintGraph.K2Node_IfThenElse", self._n("IfThenElse", tag), x, y)
        return (n.pin("execute").pin("Condition", cat="bool", default="true")
                .pin("then", out=True, friendly="true").pin("else", out=True, friendly="false"))

    def call(self, tag, owner, func, x, y, pure=False, self_ctx=False, target=None):
        ref = (f'FunctionReference=(MemberName="{func}",bSelfContext=True)' if self_ctx else
               f'FunctionReference=(MemberParent="{_cls(owner)}",MemberName="{func}")')
        n = Node(self, "/Script/BlueprintGraph.K2Node_CallFunction", self._n("CallFunction", tag), x, y, [ref])
        if not pure:
            n.pin("execute").pin("then", out=True)
        n.pin("self", cat="object", obj=_cls(target or owner), friendly="Target")
        return n

    def get(self, tag, member, x, y, cat, sub="", obj=None, owner=None):
        ref = (f'VariableReference=(MemberParent="{ENGINE.format(owner)}",MemberName="{member}",bSelfContext=True)'
               if owner else f'VariableReference=(MemberName="{member}",bSelfContext=True)')
        n = Node(self, "/Script/BlueprintGraph.K2Node_VariableGet", self._n("VariableGet", tag), x, y, [ref])
        return n.pin(member, out=True, cat=cat, sub=sub, obj=obj)

    def set(self, tag, member, x, y, cat, sub="", obj=None, owner=None, value=None):
        ref = (f'VariableReference=(MemberParent="{ENGINE.format(owner)}",MemberName="{member}")'
               if owner else f'VariableReference=(MemberName="{member}",bSelfContext=True)')
        n = Node(self, "/Script/BlueprintGraph.K2Node_VariableSet", self._n("VariableSet", tag), x, y, [ref])
        n.pin("execute").pin("then", out=True).pin(member, cat=cat, sub=sub, obj=obj, default=value)
        if owner:
            n.pin("self", cat="object", obj=ENGINE.format(owner), friendly="Target")
        return n

    # ---- wiring -------------------------------------------------------------
    @staticmethod
    def link(a, b):
        """a: output pin, b: input pin."""
        assert a.out and not b.out, (a.node.name, a.name, b.node.name, b.name)
        a.links.append(b)
        b.links.append(a)

    def dump(self):
        return "\r\n".join(n.text() for n in self.nodes) + "\r\n"

    def check(self):
        """Every exec input reachable, no duplicate names, links symmetric."""
        names = [n.name for n in self.nodes]
        assert len(names) == len(set(names)), "duplicate node names"
        for n in self.nodes:
            for p in n.pins.values():
                for q in p.links:
                    assert p in q.links
        return len(self.nodes), sum(len(p.links) for n in self.nodes for p in n.pins.values()) // 2


# ---------------------------------------------------------------------------
# Shorthand layer: pin types as short codes, so big graphs stay readable.
#   e exec | b bool | i int | f float | d double | n name | s string | v vector | r rotator
#   o / o:Actor / o:/Game/...BP_Arthur.BP_Arthur_C  object of that class
BPCLASS = "/Script/Engine.BlueprintGeneratedClass'{}'"


def _ptype(code):
    if code == "e":
        return dict(cat="exec")
    if code == "b":
        return dict(cat="bool")
    if code == "i":
        return dict(cat="int")
    if code == "f":
        return dict(cat="real", sub="float")
    if code == "d":
        return dict(cat="real", sub="double")
    if code == "n":
        return dict(cat="name")
    if code == "s":
        return dict(cat="string")
    if code == "v":
        return dict(cat="struct", obj=STRUCT.format("Vector"))
    if code == "r":
        return dict(cat="struct", obj=STRUCT.format("Rotator"))
    if code == "o":
        return dict(cat="object")
    if code.startswith("o:"):
        c = code[2:]
        return dict(cat="object", obj=BPCLASS.format(c) if c.startswith("/Game/") else ENGINE.format(c))
    if code.startswith("a:"):
        d = _ptype("o:" + code[2:])
        d["array"] = True
        return d
    raise ValueError(code)


def _fmt(code, value):
    if value is None:
        return None
    if code == "v":
        return ",".join(f"{float(c):.6f}" for c in value)
    if code == "b":
        return "true" if value else "false"
    if code in ("f", "d"):
        return f"{float(value):.6f}"
    return str(value)


class G(Graph):
    """Graph with shorthand helpers. ins/outs: {pin: code} or {pin: (code, default)}."""

    def fn(self, tag, owner, func, x, y, ins=None, outs=None, pure=True, target=None, self_ctx=False):
        n = self.call(tag, owner, func, x, y, pure=pure, target=target, self_ctx=self_ctx)
        for name, spec in (ins or {}).items():
            code, dv = spec if isinstance(spec, tuple) else (spec, None)
            n.pin(name, default=_fmt(code, dv), **_ptype(code))
        for name, code in (outs or {}).items():
            n.pin(name, out=True, **_ptype(code))
        return n

    def math(self, tag, func, x, y, ins, out="d"):
        return self.fn(tag, "KismetMathLibrary", func, x, y, ins, {"ReturnValue": out})

    def seq(self, tag, x, y, n=2):
        node = Node(self, "/Script/BlueprintGraph.K2Node_ExecutionSequence", self._n("ExecutionSequence", tag), x, y)
        node.pin("execute")
        for i in range(n):
            node.pin(f"then_{i}", out=True, friendly=f"Then {i}")
        return node

    def switch_name(self, tag, x, y, options):
        props = [f'PinNames({i})="{o}"' for i, o in enumerate(options)]
        props += ['FunctionName="NotEqual_NameName"', f'FunctionClass="{ENGINE.format("KismetMathLibrary")}"']
        node = Node(self, "/Script/BlueprintGraph.K2Node_SwitchName", self._n("SwitchName", tag), x, y, props)
        node.pin("execute").pin("Selection", cat="name").pin("Default", out=True)
        for o in options:
            node.pin(o, out=True)
        return node

    def cast(self, tag, bp_class_path, display, x, y):
        """Pure cast to a Blueprint class. Output pin is 'As<display>'."""
        node = Node(self, "/Script/BlueprintGraph.K2Node_DynamicCast", self._n("DynamicCast", tag), x, y,
                    [f'TargetType="{BPCLASS.format(bp_class_path)}"', "PureState=Pure"])
        node.pin("Object", cat="object")
        node.pin(f"As{display}", out=True, cat="object", obj=BPCLASS.format(bp_class_path))
        node.pin("bSuccess", out=True, cat="bool")
        return node

    def var(self, tag, member, code, x, y, owner_bp=None):
        """Get a variable: own (owner_bp None) or on another Blueprint class (needs 'self' pin wired)."""
        if owner_bp is None:
            return self.get(tag, member, x, y, **_ptype(code))
        node = Node(self, "/Script/BlueprintGraph.K2Node_VariableGet", self._n("VariableGet", tag), x, y,
                    [f'VariableReference=(MemberParent="{BPCLASS.format(owner_bp)}",MemberName="{member}")'])
        node.pin(member, out=True, **_ptype(code))
        node.pin("self", cat="object", obj=BPCLASS.format(owner_bp), friendly="Target")
        return node

    def setv(self, tag, member, code, x, y, value=None, owner_bp=None):
        if owner_bp is None:
            return self.set(tag, member, x, y, value=_fmt(code, value), **_ptype(code))
        node = Node(self, "/Script/BlueprintGraph.K2Node_VariableSet", self._n("VariableSet", tag), x, y,
                    [f'VariableReference=(MemberParent="{BPCLASS.format(owner_bp)}",MemberName="{member}")'])
        node.pin("execute").pin("then", out=True).pin(member, default=_fmt(code, value), **_ptype(code))
        node.pin("self", cat="object", obj=BPCLASS.format(owner_bp), friendly="Target")
        return node

    def chain(self, *nodes):
        """Link then -> execute down a list of impure nodes."""
        for a, b in zip(nodes, nodes[1:]):
            self.link(a["then"], b["execute"])
        return nodes[-1]
