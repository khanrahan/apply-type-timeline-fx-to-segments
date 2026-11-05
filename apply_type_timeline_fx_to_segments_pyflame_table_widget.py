"""PyFlame Table Widget Module.

Script Version: 2.0.0
URL: http://www.github.com/khanrahan/
Creation Date: 11.02.26
Update Date: 11.05.26

Description:
    This module provides the PyFlameTableWidget widget class for creating
    Flame-themed table widgets with enhanced functionality.

Credits:
    All the credit goes to Mike Vaglienty and his incredible PyFlame Library
    that he has very generously shared with us. You can find more information
    about the library and its usage at http://logik-portal.com/#pyflame/
"""

import contextlib
from collections.abc import Iterator

from PySide6 import QtCore, QtWidgets

from apply_type_timeline_fx_to_segments_pyflame_colors import PyFlameColors


class PyFlameTableWidget(QtWidgets.QTableWidget):
    """Custom Qt Widget Flame Table Widget.

    A custom table widget with Flame-style theming and enhanced functionality
    for working with tabular data. Provides convenient methods for
    adding/retrieving items by column name or index, and includes built-in
    sorting and row selection.

    Key Features:
        - Flame-themed styling with dark background and custom colors
        - Column access by name (string) or index (integer)
        - Automatic sorting enabled by default
        - Row-based selection behavior
        - Alternating row colors for better readability
        - Efficient O(1) column name lookups
        - Input validation for column headers and indices

    Usage:
        Basic initialization:
            >>> table = PyFlameTableWidget(['Name', 'Age', 'City'])
            >>> table.add_item(0, 'Name', 'John')
            >>> table.add_item(0, 'Age', '30')
            >>> table.add_item(0, 'City', 'New York')

        Accessing items by column name:
            >>> table.add_item(1, 'Name', 'Jane')  # Using column name
            >>> item = table.get_item(0, 'Name')   # Get by column name

        Accessing items by column index:
            >>> table.add_item(2, 0, 'Bob')        # Using column index
            >>> item = table.get_item(1, 0)        # Get by column index

        Getting selected rows:
            >>> selected = table.get_selected_rows()
            >>> # Returns: [{'Name': 'John', 'Age': '30', ...]

    Note:
        - Column headers must be unique, non-empty strings
        - Row and column indices are 0-based
        - All cell values are stored as strings
        - Vertical header is hidden by default
        - Writing a cell while the table is sorted by that column moves the
          row, so later writes in a loop land on the wrong row. Run such
          loops inside sorting_paused(); the table is re-sorted afterwards.
    """

    def __init__(self, column_headers: list[str]) -> None:
        """Initialize the PyFlameTableWidget instance.

        Sets up the table widget with the specified column headers, validates
        the input, initializes table properties, applies Flame-themed styling,
        and configures headers.

        Args:
            column_headers: List of column header names. Must be non-empty,
                contain no duplicates, and all elements must be non-empty
                strings. The order of headers determines the column order in
                the table.

        Raises:
            ValueError: If column_headers is empty, contains duplicates, or
                contains empty strings.

        Attributes:
            _column_headers (list[str]): List of column header names in order.
                Maintains the original order of columns as specified during
                initialization. Used for column ordering and header labels.

            _column_headers_map (dict[str, int]): Dictionary mapping column
                header names to their zero-based indices. Provides O(1) lookup
                performance for column name to index conversion. Created during
                initialization from _column_headers.

            _header_horiz (QHeaderView): Horizontal header widget. Configured
                with left alignment and custom Flame-themed styling.

            _header_vert (QHeaderView): Vertical header widget. Hidden by
                default and configured with custom styling.
        """
        super().__init__()

        self._check_column_headers(column_headers)
        self._column_headers = column_headers
        self._column_headers_map = {
            name: index for index, name in enumerate(column_headers)
        }
        self._init_table_properties()
        self._init_table_stylesheet()
        self._init_headers()

    def _check_column_headers(self, column_headers: list[str]) -> None:
        """Check column headers for validity.

        Args:
            column_headers: List of column header names to validate.

        Raises:
            ValueError: If column_headers is empty, contains duplicates, or
                contains empty strings.
        """
        if not column_headers:
            raise ValueError('column_headers cannot be empty')
        if len(column_headers) != len(set(column_headers)):
            raise ValueError('column_headers contains duplicates')
        if any(not header or not isinstance(header, str) for header in column_headers):
            raise ValueError('All column headers must be non-empty strings')

    def _init_table_properties(self) -> None:
        """Initialize basic table widget properties.

        Sets up size, column count, sorting, selection behavior, and
        header labels.
        """
        self.setMinimumSize(500, 250)
        self.setColumnCount(len(self._column_headers))
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(True)
        self.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.setHorizontalHeaderLabels(self._column_headers)

    def _init_table_stylesheet(self) -> None:
        """Initialize all stylesheets for the table widget."""
        self.setStyleSheet(f"""
            QTableWidget {{
                background-color: {PyFlameColors.BG_DARKEST};
                alternate-background-color: {PyFlameColors.BG_DARKER};
                color: {PyFlameColors.TEXT_BRIGHT};
                font: 14px 'Discreet';
                gridline-color: {PyFlameColors.BG_DARKEST}}}
            QTableWidget::item {{
                border: 0px 10px 0px 0px;
                padding: 0px 15px 0px 5px}}
            QTableWidget::item:selected {{
                color: {PyFlameColors.TEXT_SELECTED};
                background-color: {PyFlameColors.BG_MEDIUM}}}
            QHeaderView::section {{
                color: black;
                font: 14px 'Discreet'}}""")

    def _init_headers(self) -> None:
        """Initialize horizontal and vertical headers.

        Sets up header properties, stylesheets, and visibility.
        """
        self._header_horiz = self.horizontalHeader()
        self._header_horiz.setDefaultAlignment(QtCore.Qt.AlignLeft)
        self._header_horiz.setStyleSheet(f"""
            ::section {{
                border: 0px;
                color: {PyFlameColors.TEXT_TABLE_HEADER};
                background-color: {PyFlameColors.BG_TABLE_HEADER};
                padding: 3px 3px 0px 8px}}""")

        self._header_vert = self.verticalHeader()
        self._header_vert.setDefaultSectionSize(24)
        self._header_vert.setVisible(False)
        self._header_vert.setStyleSheet("""
            ::section {
                border: 0px;
                padding: 0px}""")

    def get_column_index(self, column_name: str) -> int:
        """Get column index by column name.

        Args:
            column_name: Name of the column header.

        Returns:
            Column index (0-based).

        Raises:
            ValueError: If column name is not found.
        """
        if column_name not in self._column_headers_map:
            raise ValueError(
                f'Column "{column_name}" not found. '
                f'Available columns: {", ".join(self._column_headers)}'
            )
        return self._column_headers_map[column_name]

    def _get_column(self, column: int | str) -> int:
        """Resolve column identifier to column index.

        Converts a column name string to its index, or returns the column
        index directly if an integer is provided.

        Args:
            column: Column index (0-based) or column name string.

        Returns:
            Column index (0-based).

        Raises:
            ValueError: If column name is not found when using string.
        """
        return (
            self.get_column_index(column) if isinstance(column, str) else column
        )

    @contextlib.contextmanager
    def sorting_paused(self) -> Iterator[None]:
        """Pause sorting while the table is being filled or updated.

        Sorting is restored to what it was before, even if an exception is
        raised, so nesting is safe. Re-enabling sorting sorts the table again.

        Yields:
            None.
        """
        was_enabled = self.isSortingEnabled()
        self.setSortingEnabled(False)
        try:
            yield
        finally:
            self.setSortingEnabled(was_enabled)

    def add_item(
        self, row: int, column: int | str, item: str
    ) -> None:
        """Add row if necessary, then add item to column.

        Nothing is changed if the arguments are rejected. The row can be an
        existing row or the next new one, so rows have to be added in order.

        Args:
            row: Row index (0-based).
            column: Column index (0-based) or column name string.
            item: Text content for the cell.

        Raises:
            ValueError: If row index is negative or beyond the next new row,
                column name is not found when using string, or if column index
                is out of range.
        """
        if row < 0:
            raise ValueError(f'Row index must be non-negative, got {row}')
        if row > self.rowCount():
            raise ValueError(
                f'Row index {row} skips ahead of the {self.rowCount()} '
                f'existing rows. Add rows in order.'
            )

        column_index = self._get_column(column)
        if column_index < 0 or column_index >= self.columnCount():
            raise ValueError(
                f'Column index {column_index} is out of range. '
                f'Valid range: 0 to {self.columnCount() - 1}'
            )

        if row == self.rowCount():
            self.insertRow(row)
        self.setItem(row, column_index, QtWidgets.QTableWidgetItem(item))

    def get_item(
        self, row: int, column: int | str
    ) -> QtWidgets.QTableWidgetItem | None:
        """Get item at specified row and column.

        Args:
            row: Row index (0-based).
            column: Column index (0-based) or column name string.

        Returns:
            QTableWidgetItem at the specified position, or None if not found.

        Raises:
            ValueError: If column name is not found when using string.
        """
        column_index = self._get_column(column)
        return self.item(row, column_index)

    def _get_row_dict(self, row: int) -> dict[str, str]:
        """Get a single row's data as a dictionary.

        Args:
            row: The row index (0-based).

        Returns:
            Dictionary with column headers as keys and cell values as values.
            All values are strings (empty string if cell is None).
        """
        return {
            self._column_headers[col]: (
                self.item(row, col).text()
                if self.item(row, col)
                else ''
            )
            for col in range(self.columnCount())
        }

    def selected_row_indices(self) -> list[int]:
        """Get the indices of the selected rows.

        Returns:
            Sorted list of unique row indices (0-based) for the selected rows.
        """
        return sorted({index.row() for index in self.selectionModel().selectedRows()})

    def get_selected_rows(self) -> list[dict[str, str]]:
        """Get data from selected visible rows as dictionaries.

        Returns:
            List of dictionaries, one per selected row. Each dictionary uses
            column header names as keys and cell values as values. All values
            are strings (empty string if cell is None).
        """
        result = []
        selected_rows = self.selectionModel().selectedRows()

        if not selected_rows:
            return result

        for row_index_model in selected_rows:
            row_index = row_index_model.row()
            if not self.isRowHidden(row_index):
                result.append(self._get_row_dict(row_index))
        return result
