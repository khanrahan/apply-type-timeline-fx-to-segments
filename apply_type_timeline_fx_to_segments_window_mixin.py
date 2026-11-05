"""Window Mixin Module.

Script Version: 2.0.0
URL: http://www.github.com/khanrahan/
Creation Date: 10.28.26
Update Date: 11.05.26

Description:
    This module provides the WindowMixin class for centering windows on the
    primary screen and finding the Flame main window to parent them to, and
    the WindowDragMixin class for dragging frameless windows.
"""

from PySide6 import QtCore, QtGui, QtWidgets

from apply_type_timeline_fx_to_segments_pyflame_colors import PyFlameColors


class WindowMixin:
    """Mixin class providing window centering and parenting functionality.

    Provides shared methods for centering windows on the primary screen and
    for finding the Flame main window, used by multiple window/dialog widget
    classes.
    """

    TEXT_EDIT_STYLESHEET = f"""
            QTextEdit {{
                color: {PyFlameColors.TEXT_PRIMARY};
                background-color: {PyFlameColors.BG_DARKER};
                selection-color: {PyFlameColors.TEXT_BRIGHT};
                selection-background-color: {PyFlameColors.BG_DARKER};
                border: none;
                padding-left: 20px;
                padding-right: 20px;
                font: 12px 'Discreet'}}"""

    _FLAME_MAIN_WINDOW_NAME = 'CF Main Window'
    _TITLE_BAR_HEIGHT = 28

    @staticmethod
    def get_flame_parent() -> QtWidgets.QWidget | None:
        """Get the Flame main window for use as a parent window.

        This is static because the parent is needed before the window using
        it exists.

        Returns:
            The Flame main window if found, otherwise None. QtWidgets can
            accept None as a parent, so returning None is safe.
        """
        for widget in QtWidgets.QApplication.topLevelWidgets():
            if widget.objectName() == WindowMixin._FLAME_MAIN_WINDOW_NAME:
                return widget
        return None

    def _center_window(self) -> None:
        """Center the window on the primary screen.

        Calculates the center position of the primary screen and moves the
        window to that position.

        Note:
            Important to note this is centering the window BEFORE it is shown.
            Until then, the frame does not include the title bar, so the
            content area is positioned with setGeometry() and shifted down by
            half of an approximate _TITLE_BAR_HEIGHT for windows that are not
            frameless.  Title bars are about 28px on macOS and about 30-37px
            on Linux, depending on the window manager.  Positioning the frame
            with move() instead is unreliable on macOS, where dialogs with a
            parent or shown with exec() end up offset by a title bar height
            each.  The full screen geometry is used rather than the available
            geometry because Flame runs fullscreen.
        """
        self.adjustSize()
        rect = self.geometry()
        rect.moveCenter(
            QtGui.QGuiApplication.primaryScreen().geometry().center())
        if not self.windowFlags() & QtCore.Qt.FramelessWindowHint:
            rect.translate(0, self._TITLE_BAR_HEIGHT // 2)
        self.setGeometry(rect)


class WindowDragMixin:
    """Mixin class for dragging a frameless window with the mouse.

    Kept apart from WindowMixin so that ordinary main windows, which also
    use WindowMixin, are not made draggable and do not lose their mouse
    presses. Inherit it before WindowMixin and the Qt base class, for
    example: class MyWindow(WindowDragMixin, WindowMixin, QtWidgets.QDialog).
    A child widget that accepts mouse presses, such as a text edit, blocks the
    drag where it is.
    """

    _start_position: QtCore.QPoint | None = None

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
        """Handle mouse press events for window dragging.

        Stores the initial mouse position when the mouse button is pressed.
        This is used to enable dragging the frameless window.

        Args:
            event: Mouse event information from Qt.
        """
        self._start_position = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:
        """Handle mouse move events for window dragging.

        Moves the window when the mouse is dragged while pressed. Does
        nothing if the mouse press was not received by this window.

        Args:
            event: Mouse event information from Qt.
        """
        if self._start_position is None:
            return

        position = event.globalPosition().toPoint()
        delta = position - self._start_position
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self._start_position = position
