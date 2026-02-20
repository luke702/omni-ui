#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QMainWindow>
#include <QSqlDatabase>
#include <QSqlTableModel>

class QTableView;
class QLineEdit;
class QPushButton;
class QLabel;

class MainWindow : public QMainWindow
{
    Q_OBJECT
public:
    explicit MainWindow(QWidget *parent = nullptr);
    ~MainWindow();

private slots:
    void onAddBook();
    void onDeleteBook();
    void onSearch();
    void onRefresh();

private:
    bool initDatabase();
    void setupUi();
    void loadBooks();

    QSqlDatabase m_db;
    QSqlTableModel *m_model = nullptr;
    QTableView *m_table = nullptr;
    QLineEdit *m_editTitle = nullptr;
    QLineEdit *m_editAuthor = nullptr;
    QLineEdit *m_editIsbn = nullptr;
    QLineEdit *m_editYear = nullptr;
    QLineEdit *m_editSearch = nullptr;
    QPushButton *m_btnAdd = nullptr;
    QPushButton *m_btnDelete = nullptr;
    QPushButton *m_btnSearch = nullptr;
    QPushButton *m_btnRefresh = nullptr;
};

#endif // MAINWINDOW_H
