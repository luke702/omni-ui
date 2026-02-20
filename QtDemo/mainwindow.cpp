#include "mainwindow.h"
#include <QApplication>
#include <QMessageBox>
#include <QSqlQuery>
#include <QSqlError>
#include <QCoreApplication>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QGroupBox>
#include <QFormLayout>
#include <QHeaderView>
#include <QTableView>
#include <QLineEdit>
#include <QPushButton>
#include <QFileInfo>
#include <QDir>

MainWindow::MainWindow(QWidget *parent)
    : QMainWindow(parent)
{
    if (!initDatabase()) {
        QString msg = QStringLiteral("无法初始化数据库，程序将退出。\n\n");
        if (m_db.isValid())
            msg += m_db.lastError().text();
        else
            msg += QStringLiteral("可能原因：缺少 SQLite 驱动插件 (plugins/sqldrivers/qsqlite.dll)");
        QMessageBox::critical(this, QStringLiteral("错误"), msg);
        QApplication::quit();
        return;
    }
    setupUi();
    loadBooks();
}

MainWindow::~MainWindow()
{
    if (m_db.isOpen())
        m_db.close();
}

bool MainWindow::initDatabase()
{
    QString dbDir = QCoreApplication::applicationDirPath();
    QString path = dbDir + QStringLiteral("/books.db");
    m_db = QSqlDatabase::addDatabase("QSQLITE");
    m_db.setDatabaseName(path);

    if (!m_db.open()) {
        return false;
    }

    QSqlQuery q(m_db);
    QString createTable = R"(
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT,
            isbn TEXT,
            year INTEGER,
            quantity INTEGER DEFAULT 1
        )
    )";
    if (!q.exec(createTable)) {
        return false;
    }
    return true;
}

void MainWindow::setupUi()
{
    setWindowTitle("图书管理系统");
    setMinimumSize(700, 500);
    resize(800, 550);

    QWidget *central = new QWidget(this);
    setCentralWidget(central);
    QVBoxLayout *mainLayout = new QVBoxLayout(central);

    // 表格
    m_table = new QTableView(this);
    m_table->setSelectionBehavior(QAbstractItemView::SelectRows);
    m_table->setSelectionMode(QAbstractItemView::SingleSelection);
    m_table->horizontalHeader()->setStretchLastSection(true);
    m_table->setAlternatingRowColors(true);
    mainLayout->addWidget(m_table);

    // 录入区域
    QGroupBox *inputGroup = new QGroupBox("添加/搜索图书", this);
    QFormLayout *formLayout = new QFormLayout(inputGroup);

    m_editTitle = new QLineEdit(this);
    m_editTitle->setPlaceholderText("书名");
    m_editAuthor = new QLineEdit(this);
    m_editAuthor->setPlaceholderText("作者");
    m_editIsbn = new QLineEdit(this);
    m_editIsbn->setPlaceholderText("ISBN");
    m_editYear = new QLineEdit(this);
    m_editYear->setPlaceholderText("出版年份");
    m_editSearch = new QLineEdit(this);
    m_editSearch->setPlaceholderText("按书名或作者搜索");

    formLayout->addRow("书名:", m_editTitle);
    formLayout->addRow("作者:", m_editAuthor);
    formLayout->addRow("ISBN:", m_editIsbn);
    formLayout->addRow("年份:", m_editYear);
    formLayout->addRow("搜索:", m_editSearch);

    QHBoxLayout *btnLayout = new QHBoxLayout();
    m_btnAdd = new QPushButton("添加", this);
    m_btnDelete = new QPushButton("删除选中", this);
    m_btnSearch = new QPushButton("搜索", this);
    m_btnRefresh = new QPushButton("刷新全部", this);

    connect(m_btnAdd, &QPushButton::clicked, this, &MainWindow::onAddBook);
    connect(m_btnDelete, &QPushButton::clicked, this, &MainWindow::onDeleteBook);
    connect(m_btnSearch, &QPushButton::clicked, this, &MainWindow::onSearch);
    connect(m_btnRefresh, &QPushButton::clicked, this, &MainWindow::onRefresh);

    btnLayout->addWidget(m_btnAdd);
    btnLayout->addWidget(m_btnDelete);
    btnLayout->addWidget(m_btnSearch);
    btnLayout->addWidget(m_btnRefresh);
    btnLayout->addStretch();
    formLayout->addRow(btnLayout);

    mainLayout->addWidget(inputGroup);
}

void MainWindow::loadBooks()
{
    if (m_model) {
        m_model->deleteLater();
    }
    m_model = new QSqlTableModel(this, m_db);
    m_model->setTable("books");
    m_model->setEditStrategy(QSqlTableModel::OnManualSubmit);
    m_model->setHeaderData(0, Qt::Horizontal, "ID");
    m_model->setHeaderData(1, Qt::Horizontal, "书名");
    m_model->setHeaderData(2, Qt::Horizontal, "作者");
    m_model->setHeaderData(3, Qt::Horizontal, "ISBN");
    m_model->setHeaderData(4, Qt::Horizontal, "年份");
    m_model->setHeaderData(5, Qt::Horizontal, "数量");
    m_model->select();
    m_table->setModel(m_model);
    m_table->hideColumn(0);
}

void MainWindow::onAddBook()
{
    QString title = m_editTitle->text().trimmed();
    if (title.isEmpty()) {
        QMessageBox::warning(this, "提示", "请输入书名。");
        return;
    }

    QString author = m_editAuthor->text().trimmed();
    QString isbn = m_editIsbn->text().trimmed();
    int year = 0;
    QString yearStr = m_editYear->text().trimmed();
    if (!yearStr.isEmpty()) {
        year = yearStr.toInt();
    }

    QSqlQuery q(m_db);
    q.prepare("INSERT INTO books (title, author, isbn, year, quantity) VALUES (?, ?, ?, ?, 1)");
    q.addBindValue(title);
    q.addBindValue(author);
    q.addBindValue(isbn);
    q.addBindValue(year);

    if (!q.exec()) {
        QMessageBox::critical(this, "错误", "添加失败: " + q.lastError().text());
        return;
    }

    m_editTitle->clear();
    m_editAuthor->clear();
    m_editIsbn->clear();
    m_editYear->clear();
    loadBooks();
    QMessageBox::information(this, "成功", "图书已添加。");
}

void MainWindow::onDeleteBook()
{
    QModelIndexList selected = m_table->selectionModel()->selectedRows();
    if (selected.isEmpty()) {
        QMessageBox::warning(this, "提示", "请先选中要删除的行。");
        return;
    }

    int row = selected.first().row();
    int id = m_model->data(m_model->index(row, 0)).toInt();

    QSqlQuery q(m_db);
    q.prepare("DELETE FROM books WHERE id = ?");
    q.addBindValue(id);
    if (!q.exec()) {
        QMessageBox::critical(this, "错误", "删除失败: " + q.lastError().text());
        return;
    }
    loadBooks();
    QMessageBox::information(this, "成功", "已删除该图书。");
}

void MainWindow::onSearch()
{
    QString keyword = m_editSearch->text().trimmed();
    if (keyword.isEmpty()) {
        m_model->setFilter("");
    } else {
        QString escaped = keyword;
        escaped.replace("'", "''");
        m_model->setFilter(QString("title LIKE '%%1%' OR author LIKE '%%1%'").arg(escaped));
    }
    m_model->select();
}

void MainWindow::onRefresh()
{
    m_editSearch->clear();
    loadBooks();
}
