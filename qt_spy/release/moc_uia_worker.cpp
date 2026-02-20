/****************************************************************************
** Meta object code from reading C++ file 'uia_worker.h'
**
** Created by: The Qt Meta Object Compiler version 67 (Qt 5.15.2)
**
** WARNING! All changes made in this file will be lost!
*****************************************************************************/

#include <memory>
#include "../../uia_worker.h"
#include <QtCore/qbytearray.h>
#include <QtCore/qmetatype.h>
#if !defined(Q_MOC_OUTPUT_REVISION)
#error "The header file 'uia_worker.h' doesn't include <QObject>."
#elif Q_MOC_OUTPUT_REVISION != 67
#error "This file was generated using the moc from 5.15.2. It"
#error "cannot be used with the include files from this version of Qt."
#error "(The moc has changed too much.)"
#endif

QT_BEGIN_MOC_NAMESPACE
QT_WARNING_PUSH
QT_WARNING_DISABLE_DEPRECATED
struct qt_meta_stringdata_UiaWorker_t {
    QByteArrayData data[19];
    char stringdata0[166];
};
#define QT_MOC_LITERAL(idx, ofs, len) \
    Q_STATIC_BYTE_ARRAY_DATA_HEADER_INITIALIZER_WITH_OFFSET(len, \
    qptrdiff(offsetof(qt_meta_stringdata_UiaWorker_t, stringdata0) + ofs \
        - idx * sizeof(QByteArrayData)) \
    )
static const qt_meta_stringdata_UiaWorker_t qt_meta_stringdata_UiaWorker = {
    {
QT_MOC_LITERAL(0, 0, 9), // "UiaWorker"
QT_MOC_LITERAL(1, 10, 7), // "started"
QT_MOC_LITERAL(2, 18, 0), // ""
QT_MOC_LITERAL(3, 19, 2), // "ok"
QT_MOC_LITERAL(4, 22, 12), // "errorMessage"
QT_MOC_LITERAL(5, 35, 7), // "stopped"
QT_MOC_LITERAL(6, 43, 22), // "elementFromPointResult"
QT_MOC_LITERAL(7, 66, 9), // "requestId"
QT_MOC_LITERAL(8, 76, 7), // "success"
QT_MOC_LITERAL(9, 84, 7), // "uiaData"
QT_MOC_LITERAL(10, 92, 8), // "debugLog"
QT_MOC_LITERAL(11, 101, 7), // "message"
QT_MOC_LITERAL(12, 109, 8), // "startUia"
QT_MOC_LITERAL(13, 118, 9), // "targetExe"
QT_MOC_LITERAL(14, 128, 8), // "recorder"
QT_MOC_LITERAL(15, 137, 7), // "stopUia"
QT_MOC_LITERAL(16, 145, 16), // "elementFromPoint"
QT_MOC_LITERAL(17, 162, 1), // "x"
QT_MOC_LITERAL(18, 164, 1) // "y"

    },
    "UiaWorker\0started\0\0ok\0errorMessage\0"
    "stopped\0elementFromPointResult\0requestId\0"
    "success\0uiaData\0debugLog\0message\0"
    "startUia\0targetExe\0recorder\0stopUia\0"
    "elementFromPoint\0x\0y"
};
#undef QT_MOC_LITERAL

static const uint qt_meta_data_UiaWorker[] = {

 // content:
       8,       // revision
       0,       // classname
       0,    0, // classinfo
       7,   14, // methods
       0,    0, // properties
       0,    0, // enums/sets
       0,    0, // constructors
       0,       // flags
       4,       // signalCount

 // signals: name, argc, parameters, tag, flags
       1,    2,   49,    2, 0x06 /* Public */,
       5,    0,   54,    2, 0x06 /* Public */,
       6,    3,   55,    2, 0x06 /* Public */,
      10,    1,   62,    2, 0x06 /* Public */,

 // slots: name, argc, parameters, tag, flags
      12,    2,   65,    2, 0x0a /* Public */,
      15,    0,   70,    2, 0x0a /* Public */,
      16,    3,   71,    2, 0x0a /* Public */,

 // signals: parameters
    QMetaType::Void, QMetaType::Bool, QMetaType::QString,    3,    4,
    QMetaType::Void,
    QMetaType::Void, QMetaType::LongLong, QMetaType::Bool, QMetaType::QVariantMap,    7,    8,    9,
    QMetaType::Void, QMetaType::QString,   11,

 // slots: parameters
    QMetaType::Void, QMetaType::QString, QMetaType::QObjectStar,   13,   14,
    QMetaType::Void,
    QMetaType::Void, QMetaType::Int, QMetaType::Int, QMetaType::LongLong,   17,   18,    7,

       0        // eod
};

void UiaWorker::qt_static_metacall(QObject *_o, QMetaObject::Call _c, int _id, void **_a)
{
    if (_c == QMetaObject::InvokeMetaMethod) {
        auto *_t = static_cast<UiaWorker *>(_o);
        Q_UNUSED(_t)
        switch (_id) {
        case 0: _t->started((*reinterpret_cast< bool(*)>(_a[1])),(*reinterpret_cast< const QString(*)>(_a[2]))); break;
        case 1: _t->stopped(); break;
        case 2: _t->elementFromPointResult((*reinterpret_cast< qint64(*)>(_a[1])),(*reinterpret_cast< bool(*)>(_a[2])),(*reinterpret_cast< const QVariantMap(*)>(_a[3]))); break;
        case 3: _t->debugLog((*reinterpret_cast< const QString(*)>(_a[1]))); break;
        case 4: _t->startUia((*reinterpret_cast< const QString(*)>(_a[1])),(*reinterpret_cast< QObject*(*)>(_a[2]))); break;
        case 5: _t->stopUia(); break;
        case 6: _t->elementFromPoint((*reinterpret_cast< int(*)>(_a[1])),(*reinterpret_cast< int(*)>(_a[2])),(*reinterpret_cast< qint64(*)>(_a[3]))); break;
        default: ;
        }
    } else if (_c == QMetaObject::IndexOfMethod) {
        int *result = reinterpret_cast<int *>(_a[0]);
        {
            using _t = void (UiaWorker::*)(bool , const QString & );
            if (*reinterpret_cast<_t *>(_a[1]) == static_cast<_t>(&UiaWorker::started)) {
                *result = 0;
                return;
            }
        }
        {
            using _t = void (UiaWorker::*)();
            if (*reinterpret_cast<_t *>(_a[1]) == static_cast<_t>(&UiaWorker::stopped)) {
                *result = 1;
                return;
            }
        }
        {
            using _t = void (UiaWorker::*)(qint64 , bool , const QVariantMap & );
            if (*reinterpret_cast<_t *>(_a[1]) == static_cast<_t>(&UiaWorker::elementFromPointResult)) {
                *result = 2;
                return;
            }
        }
        {
            using _t = void (UiaWorker::*)(const QString & );
            if (*reinterpret_cast<_t *>(_a[1]) == static_cast<_t>(&UiaWorker::debugLog)) {
                *result = 3;
                return;
            }
        }
    }
}

QT_INIT_METAOBJECT const QMetaObject UiaWorker::staticMetaObject = { {
    QMetaObject::SuperData::link<QObject::staticMetaObject>(),
    qt_meta_stringdata_UiaWorker.data,
    qt_meta_data_UiaWorker,
    qt_static_metacall,
    nullptr,
    nullptr
} };


const QMetaObject *UiaWorker::metaObject() const
{
    return QObject::d_ptr->metaObject ? QObject::d_ptr->dynamicMetaObject() : &staticMetaObject;
}

void *UiaWorker::qt_metacast(const char *_clname)
{
    if (!_clname) return nullptr;
    if (!strcmp(_clname, qt_meta_stringdata_UiaWorker.stringdata0))
        return static_cast<void*>(this);
    return QObject::qt_metacast(_clname);
}

int UiaWorker::qt_metacall(QMetaObject::Call _c, int _id, void **_a)
{
    _id = QObject::qt_metacall(_c, _id, _a);
    if (_id < 0)
        return _id;
    if (_c == QMetaObject::InvokeMetaMethod) {
        if (_id < 7)
            qt_static_metacall(this, _c, _id, _a);
        _id -= 7;
    } else if (_c == QMetaObject::RegisterMethodArgumentMetaType) {
        if (_id < 7)
            *reinterpret_cast<int*>(_a[0]) = -1;
        _id -= 7;
    }
    return _id;
}

// SIGNAL 0
void UiaWorker::started(bool _t1, const QString & _t2)
{
    void *_a[] = { nullptr, const_cast<void*>(reinterpret_cast<const void*>(std::addressof(_t1))), const_cast<void*>(reinterpret_cast<const void*>(std::addressof(_t2))) };
    QMetaObject::activate(this, &staticMetaObject, 0, _a);
}

// SIGNAL 1
void UiaWorker::stopped()
{
    QMetaObject::activate(this, &staticMetaObject, 1, nullptr);
}

// SIGNAL 2
void UiaWorker::elementFromPointResult(qint64 _t1, bool _t2, const QVariantMap & _t3)
{
    void *_a[] = { nullptr, const_cast<void*>(reinterpret_cast<const void*>(std::addressof(_t1))), const_cast<void*>(reinterpret_cast<const void*>(std::addressof(_t2))), const_cast<void*>(reinterpret_cast<const void*>(std::addressof(_t3))) };
    QMetaObject::activate(this, &staticMetaObject, 2, _a);
}

// SIGNAL 3
void UiaWorker::debugLog(const QString & _t1)
{
    void *_a[] = { nullptr, const_cast<void*>(reinterpret_cast<const void*>(std::addressof(_t1))) };
    QMetaObject::activate(this, &staticMetaObject, 3, _a);
}
QT_WARNING_POP
QT_END_MOC_NAMESPACE
