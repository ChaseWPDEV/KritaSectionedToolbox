from PyQt5.QtCore import Qt, QTimer, QRect, QSize, QPoint
from PyQt5.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QLayout,
    QToolButton,
    QScrollArea,
    QPushButton,
)
from krita import DockWidget, DockWidgetFactory, DockWidgetFactoryBase, Krita


class FlowLayout(QLayout):
    def __init__(self, parent=None, h_spacing=4, v_spacing=4):
        super().__init__(parent)
        self._h_spacing = h_spacing
        self._v_spacing = v_spacing
        self._items = []

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientations(Qt.Orientation(0))

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        return size + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _do_layout(self, rect, test_only):
        m = self.contentsMargins()
        r = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line_h = r.x(), r.y(), 0
        for item in self._items:
            w = item.sizeHint().width()
            h = item.sizeHint().height()
            next_x = x + w + self._h_spacing
            if next_x - self._h_spacing > r.right() and line_h > 0:
                x = r.x()
                y += line_h + self._v_spacing
                next_x = x + w + self._h_spacing
                line_h = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), item.sizeHint()))
            x = next_x
            line_h = max(line_h, h)
        return y + line_h - rect.y() + m.bottom()


SECTION_NAMES = [
    "Vector",
    "Drawing",
    "Transform",
    "Color",
    "Reference",
    "Selection",
    "Navigation",
]


class SectionedToolboxDocker(DockWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sectioned Toolbox")

        root = QWidget(self)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(6, 6, 6, 6)
        root_layout.setSpacing(6)

        self.refresh_button = QPushButton("Refresh from native toolbox", root)
        self.refresh_button.clicked.connect(self.rebuild)
        root_layout.addWidget(self.refresh_button)

        self.scroll = QScrollArea(root)
        self.scroll.setWidgetResizable(True)
        root_layout.addWidget(self.scroll)

        self.container = QWidget(self.scroll)
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(8)
        self.scroll.setWidget(self.container)

        self.setWidget(root)

        # Delay to let Krita UI fully initialize
        QTimer.singleShot(500, self.rebuild)

    def canvasChanged(self, canvas):
        QTimer.singleShot(500, self.rebuild)

    def clear_layout(self):
        while self.container_layout.count():
            item = self.container_layout.takeAt(0)
            widget = item.widget()
            layout = item.layout()

            if widget:
                widget.deleteLater()
            elif layout:
                while layout.count():
                    child = layout.takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()
                layout.deleteLater()

    def find_native_toolbox(self):
        win = Krita.instance().activeWindow()
        if not win:
            return None

        qwin = win.qwindow()
        if not qwin:
            return None

        for widget in qwin.findChildren(QWidget):
            try:
                if widget.metaObject().className() == "KoToolBox":
                    return widget
            except Exception:
                continue

        return None

    def iter_sections(self, toolbox_widget):
        # Collect all toolbox buttons
        buttons = []
        for w in toolbox_widget.findChildren(QWidget):
            try:
                if w.metaObject().className() == "KoToolBoxButton":
                    buttons.append(w)
            except Exception:
                continue

        if not buttons:
            return []

        # Sort top-to-bottom using position relative to toolbox widget
        def rel_y(b):
            try:
                return b.mapTo(toolbox_widget, b.rect().topLeft()).y()
            except Exception:
                return 0

        buttons.sort(key=rel_y)

        sections = []
        current = []

        last_y = None
        GAP_THRESHOLD = 36  # tweak if needed

        for b in buttons:
            y = rel_y(b)

            if last_y is not None and abs(y - last_y) > GAP_THRESHOLD:
                sections.append(current)
                current = []

            current.append(b)
            last_y = y

        if current:
            sections.append(current)

        return sections

    def make_button_clone(self, source_button, parent):
        btn = QToolButton(parent)
        btn.setToolButtonStyle(Qt.ToolButtonIconOnly)
        btn.setAutoRaise(False)

        action = source_button.defaultAction()
        if action is not None:
            btn.setDefaultAction(action)
        else:
            btn.setIcon(source_button.icon())
            btn.setToolTip(source_button.toolTip())
            btn.setCheckable(source_button.isCheckable())
            btn.setChecked(source_button.isChecked())
            btn.clicked.connect(source_button.click)

        try:
            btn.setIconSize(source_button.iconSize())
        except Exception:
            pass

        return btn

    def rebuild(self):
        self.clear_layout()

        toolbox_widget = self.find_native_toolbox()

        if toolbox_widget is None:
            msg = QLabel(
                "Native toolbox not found.\n"
                "Make sure a document is open and the Toolbox docker is visible.",
                self.container,
            )
            msg.setWordWrap(True)
            self.container_layout.addWidget(msg)
            self.container_layout.addStretch(1)
            return

        sections = self.iter_sections(toolbox_widget)

        if not sections:
            msg = QLabel(
                "No toolbox sections detected.\n"
                "Krita UI structure may have changed.",
                self.container,
            )
            msg.setWordWrap(True)
            self.container_layout.addWidget(msg)
            self.container_layout.addStretch(1)
            return

        for i, section_buttons in enumerate(sections):
            name = (
                SECTION_NAMES[i]
                if i < len(SECTION_NAMES)
                else f"Tools {i+1}"
            )

            # Heading
            heading = QLabel(name, self.container)
            font = heading.font()
            font.setBold(True)
            heading.setFont(font)
            self.container_layout.addWidget(heading)

            # Flow of buttons (wraps like flexbox flex-start)
            flow_wrap = QWidget(self.container)
            flow = FlowLayout(flow_wrap, h_spacing=4, v_spacing=4)

            for src in section_buttons:
                clone = self.make_button_clone(src, flow_wrap)
                if not clone:
                    continue
                flow.addWidget(clone)

            self.container_layout.addWidget(flow_wrap)

        self.container_layout.addStretch(1)


Krita.instance().addDockWidgetFactory(
    DockWidgetFactory(
        "sectioned_toolbox",
        DockWidgetFactoryBase.DockLeft,
        SectionedToolboxDocker,
    )
)