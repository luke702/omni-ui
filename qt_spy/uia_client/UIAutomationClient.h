/*
 * UIA Client interface definitions for MinGW when system UIAutomationClient.h
 * does not define IUIAutomation / IUIAutomationElement (e.g. MinGW's WIDL-generated
 * client header only has constants). Compatible with Windows UIAutomationClient.dll.
 * Based on Windows SDK UIAutomationClient.idl / Wine uiautomationclient.idl.
 */
#ifndef QTSPY_UIA_CLIENT_UIAUTOMATIONCLIENT_H
#define QTSPY_UIA_CLIENT_UIAUTOMATIONCLIENT_H

#ifndef COM_NO_WINDOWS_H
#include <windows.h>
#include <ole2.h>
#endif
#include <oaidl.h>

/* MinGW uiautomationcore.h provides PROPERTYID, PATTERNID, EVENTID, VARIANT, BSTR */
#include <uiautomationcore.h>

#ifdef __cplusplus
extern "C" {
#endif

/* TreeScope and UIA_HWND (MinGW uiautomationcore.h may not define these) */
#ifndef QTSPY_UIA_TREESCOPE_DEFINED
#define QTSPY_UIA_TREESCOPE_DEFINED
typedef void *UIA_HWND;
enum TreeScope {
    TreeScope_None        = 0x0,
    TreeScope_Element     = 0x1,
    TreeScope_Children    = 0x2,
    TreeScope_Descendants = 0x4,
    TreeScope_Parent      = 0x8,
    TreeScope_Ancestors   = 0x10,
    TreeScope_Subtree     = TreeScope_Element | TreeScope_Children | TreeScope_Descendants
};
#endif

/* Pattern IDs (subset; MinGW uiautomationclient.h may already define) */
#ifndef UIA_ValuePatternId
#define UIA_ValuePatternId 10002
#endif

/* Property IDs (subset) */
#ifndef UIA_AutomationIdPropertyId
#define UIA_AutomationIdPropertyId 30011
#endif
#ifndef UIA_ControlTypePropertyId
#define UIA_ControlTypePropertyId 30003
#endif
#ifndef UIA_ValueValuePropertyId
#define UIA_ValueValuePropertyId 30045
#endif
#ifndef UIA_EditControlTypeId
#define UIA_EditControlTypeId 50004
#endif

/* Forward declarations */
typedef interface IUIAutomationElement IUIAutomationElement;
typedef interface IUIAutomationCondition IUIAutomationCondition;
typedef interface IUIAutomationTreeWalker IUIAutomationTreeWalker;
typedef interface IUIAutomation IUIAutomation;
typedef interface IUIAutomationFocusChangedEventHandler IUIAutomationFocusChangedEventHandler;
typedef interface IUIAutomationPropertyChangedEventHandler IUIAutomationPropertyChangedEventHandler;
typedef interface IUIAutomationValuePattern IUIAutomationValuePattern;

/* GUIDs */
#ifndef DEFINE_GUID
#ifdef INITGUID
#define DEFINE_GUID(name, l, w1, w2, b1, b2, b3, b4, b5, b6, b7, b8) \
    EXTERN_C const GUID name = { l, w1, w2, { b1, b2, b3, b4, b5, b6, b7, b8 } }
#else
#define DEFINE_GUID(name, l, w1, w2, b1, b2, b3, b4, b5, b6, b7, b8) \
    EXTERN_C const GUID name
#endif
#endif

#ifndef __IUIAutomation_INTERFACE_DEFINED__
#define __IUIAutomation_INTERFACE_DEFINED__
#define __IUIAutomationElement_INTERFACE_DEFINED__
#define __IUIAutomationCondition_INTERFACE_DEFINED__
#define __IUIAutomationTreeWalker_INTERFACE_DEFINED__
#define __IUIAutomationFocusChangedEventHandler_INTERFACE_DEFINED__
#define __IUIAutomationPropertyChangedEventHandler_INTERFACE_DEFINED__
#define __IUIAutomationValuePattern_INTERFACE_DEFINED__

/* CLSID_CUIAutomation (Microsoft: ff48dba4-60ef-4201-aa87-54103eef594e) */
DEFINE_GUID(CLSID_CUIAutomation, 0xff48dba4, 0x60ef, 0x4201, 0xaa,0x87, 0x54,0x10,0x3e,0xef,0x59,0x4e);
/* IID_IUIAutomation */
DEFINE_GUID(IID_IUIAutomation, 0x30cbe57d, 0xd9d0, 0x452a, 0xab,0x13, 0x7a,0xc5,0xac,0x48,0x25,0xee);
/* IID_IUIAutomationElement */
DEFINE_GUID(IID_IUIAutomationElement, 0xd22108aa, 0x8ac4, 0x4c5e, 0x9e,0x59, 0x60,0x9e,0x2c,0x2e,0xee,0x74);
/* IID_IUIAutomationCondition */
DEFINE_GUID(IID_IUIAutomationCondition, 0x352ffba8, 0x0973, 0x437c, 0xa6,0x1f, 0xf6,0x4c,0xaf,0xd8,0x1d,0xf9);
/* IID_IUIAutomationTreeWalker */
DEFINE_GUID(IID_IUIAutomationTreeWalker, 0x4042c624, 0x389c, 0x4afc, 0xa6,0x30, 0x9d,0xf8,0x54,0xa5,0x41,0xfc);
/* IID_IUIAutomationFocusChangedEventHandler */
DEFINE_GUID(IID_IUIAutomationFocusChangedEventHandler, 0xc270f6b5, 0x5c69, 0x4290, 0x97,0x45, 0x7a,0x7f,0x97,0x16,0x94,0x68);
/* IID_IUIAutomationPropertyChangedEventHandler */
DEFINE_GUID(IID_IUIAutomationPropertyChangedEventHandler, 0x40cd37d4, 0xc756, 0x4b0c, 0x8c,0x6f, 0xbd,0xdf,0xee,0xb1,0x3b,0x50);
/* IID_IUIAutomationValuePattern */
DEFINE_GUID(IID_IUIAutomationValuePattern, 0xa94cd8b1, 0x0844, 0x4cd6, 0x9d,0x2d, 0x64,0x05,0x36,0xab,0xa1,0x5f);

/*****************************************************************************
 * IUIAutomationCondition
 */
#if defined(__cplusplus) && !defined(CINTERFACE)
struct IUIAutomationCondition : public IUnknown { };
#else
typedef struct IUIAutomationConditionVtbl {
    HRESULT (STDMETHODCALLTYPE *QueryInterface)(IUIAutomationCondition *This, REFIID riid, void **ppvObject);
    ULONG (STDMETHODCALLTYPE *AddRef)(IUIAutomationCondition *This);
    ULONG (STDMETHODCALLTYPE *Release)(IUIAutomationCondition *This);
} IUIAutomationConditionVtbl;
struct IUIAutomationCondition { IUIAutomationConditionVtbl *lpVtbl; };
#endif

/*****************************************************************************
 * IUIAutomationTreeWalker
 */
#if defined(__cplusplus) && !defined(CINTERFACE)
struct IUIAutomationTreeWalker : public IUnknown
{
    virtual HRESULT STDMETHODCALLTYPE GetParentElement(IUIAutomationElement *element, IUIAutomationElement **parent) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetFirstChildElement(IUIAutomationElement *element, IUIAutomationElement **first) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetLastChildElement(IUIAutomationElement *element, IUIAutomationElement **last) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetNextSiblingElement(IUIAutomationElement *element, IUIAutomationElement **next) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetPreviousSiblingElement(IUIAutomationElement *element, IUIAutomationElement **previous) = 0;
    virtual HRESULT STDMETHODCALLTYPE NormalizeElement(IUIAutomationElement *element, IUIAutomationElement **normalized) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetParentElementBuildCache(IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **parent) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetFirstChildElementBuildCache(IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **first) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetLastChildElementBuildCache(IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **last) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetNextSiblingElementBuildCache(IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **next) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetPreviousSiblingElementBuildCache(IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **previous) = 0;
    virtual HRESULT STDMETHODCALLTYPE NormalizeElementBuildCache(IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **normalized) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_Condition(IUIAutomationCondition **condition) = 0;
};
#else
typedef struct IUIAutomationTreeWalkerVtbl {
    HRESULT (STDMETHODCALLTYPE *QueryInterface)(IUIAutomationTreeWalker *This, REFIID riid, void **ppvObject);
    ULONG (STDMETHODCALLTYPE *AddRef)(IUIAutomationTreeWalker *This);
    ULONG (STDMETHODCALLTYPE *Release)(IUIAutomationTreeWalker *This);
    HRESULT (STDMETHODCALLTYPE *GetParentElement)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUIAutomationElement **parent);
    HRESULT (STDMETHODCALLTYPE *GetFirstChildElement)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUIAutomationElement **first);
    HRESULT (STDMETHODCALLTYPE *GetLastChildElement)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUIAutomationElement **last);
    HRESULT (STDMETHODCALLTYPE *GetNextSiblingElement)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUIAutomationElement **next);
    HRESULT (STDMETHODCALLTYPE *GetPreviousSiblingElement)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUIAutomationElement **previous);
    HRESULT (STDMETHODCALLTYPE *NormalizeElement)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUIAutomationElement **normalized);
    HRESULT (STDMETHODCALLTYPE *GetParentElementBuildCache)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **parent);
    HRESULT (STDMETHODCALLTYPE *GetFirstChildElementBuildCache)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **first);
    HRESULT (STDMETHODCALLTYPE *GetLastChildElementBuildCache)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **last);
    HRESULT (STDMETHODCALLTYPE *GetNextSiblingElementBuildCache)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **next);
    HRESULT (STDMETHODCALLTYPE *GetPreviousSiblingElementBuildCache)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **previous);
    HRESULT (STDMETHODCALLTYPE *NormalizeElementBuildCache)(IUIAutomationTreeWalker *This, IUIAutomationElement *element, IUnknown *cacheRequest, IUIAutomationElement **normalized);
    HRESULT (STDMETHODCALLTYPE *get_Condition)(IUIAutomationTreeWalker *This, IUIAutomationCondition **condition);
} IUIAutomationTreeWalkerVtbl;
struct IUIAutomationTreeWalker { IUIAutomationTreeWalkerVtbl *lpVtbl; };
#endif

/*****************************************************************************
 * IUIAutomationFocusChangedEventHandler
 */
#if defined(__cplusplus) && !defined(CINTERFACE)
struct IUIAutomationFocusChangedEventHandler : public IUnknown
{
    virtual HRESULT STDMETHODCALLTYPE HandleFocusChangedEvent(IUIAutomationElement *sender) = 0;
};
#else
typedef struct IUIAutomationFocusChangedEventHandlerVtbl {
    HRESULT (STDMETHODCALLTYPE *QueryInterface)(IUIAutomationFocusChangedEventHandler *This, REFIID riid, void **ppvObject);
    ULONG (STDMETHODCALLTYPE *AddRef)(IUIAutomationFocusChangedEventHandler *This);
    ULONG (STDMETHODCALLTYPE *Release)(IUIAutomationFocusChangedEventHandler *This);
    HRESULT (STDMETHODCALLTYPE *HandleFocusChangedEvent)(IUIAutomationFocusChangedEventHandler *This, IUIAutomationElement *sender);
} IUIAutomationFocusChangedEventHandlerVtbl;
struct IUIAutomationFocusChangedEventHandler { IUIAutomationFocusChangedEventHandlerVtbl *lpVtbl; };
#endif

/*****************************************************************************
 * IUIAutomationPropertyChangedEventHandler
 */
#if defined(__cplusplus) && !defined(CINTERFACE)
struct IUIAutomationPropertyChangedEventHandler : public IUnknown
{
    virtual HRESULT STDMETHODCALLTYPE HandlePropertyChangedEvent(IUIAutomationElement *sender, PROPERTYID propertyId, VARIANT newValue) = 0;
};
#else
typedef struct IUIAutomationPropertyChangedEventHandlerVtbl {
    HRESULT (STDMETHODCALLTYPE *QueryInterface)(IUIAutomationPropertyChangedEventHandler *This, REFIID riid, void **ppvObject);
    ULONG (STDMETHODCALLTYPE *AddRef)(IUIAutomationPropertyChangedEventHandler *This);
    ULONG (STDMETHODCALLTYPE *Release)(IUIAutomationPropertyChangedEventHandler *This);
    HRESULT (STDMETHODCALLTYPE *HandlePropertyChangedEvent)(IUIAutomationPropertyChangedEventHandler *This, IUIAutomationElement *sender, PROPERTYID propertyId, VARIANT newValue);
} IUIAutomationPropertyChangedEventHandlerVtbl;
struct IUIAutomationPropertyChangedEventHandler { IUIAutomationPropertyChangedEventHandlerVtbl *lpVtbl; };
#endif

/*****************************************************************************
 * IUIAutomationValuePattern
 */
#if defined(__cplusplus) && !defined(CINTERFACE)
struct IUIAutomationValuePattern : public IUnknown
{
    virtual HRESULT STDMETHODCALLTYPE SetValue(const BSTR value) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentValue(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentIsReadOnly(BOOL *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CachedValue(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CachedIsReadOnly(BOOL *retVal) = 0;
};
#else
typedef struct IUIAutomationValuePatternVtbl {
    HRESULT (STDMETHODCALLTYPE *QueryInterface)(IUIAutomationValuePattern *This, REFIID riid, void **ppvObject);
    ULONG (STDMETHODCALLTYPE *AddRef)(IUIAutomationValuePattern *This);
    ULONG (STDMETHODCALLTYPE *Release)(IUIAutomationValuePattern *This);
    HRESULT (STDMETHODCALLTYPE *SetValue)(IUIAutomationValuePattern *This, const BSTR value);
    HRESULT (STDMETHODCALLTYPE *get_CurrentValue)(IUIAutomationValuePattern *This, BSTR *retVal);
    HRESULT (STDMETHODCALLTYPE *get_CurrentIsReadOnly)(IUIAutomationValuePattern *This, BOOL *retVal);
    HRESULT (STDMETHODCALLTYPE *get_CachedValue)(IUIAutomationValuePattern *This, BSTR *retVal);
    HRESULT (STDMETHODCALLTYPE *get_CachedIsReadOnly)(IUIAutomationValuePattern *This, BOOL *retVal);
} IUIAutomationValuePatternVtbl;
struct IUIAutomationValuePattern { IUIAutomationValuePatternVtbl *lpVtbl; };
#endif

/*****************************************************************************
 * IUIAutomationElement (methods used by qt_spy; vtable order per Windows SDK IDL)
 */
#if defined(__cplusplus) && !defined(CINTERFACE)
struct IUIAutomationElement : public IUnknown
{
    /* Current property getters (exact order from SDK) */
    virtual HRESULT STDMETHODCALLTYPE get_CurrentProcessId(int *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentControlType(int *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentLocalizedControlType(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentName(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentAcceleratorKey(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentAccessKey(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentHasKeyboardFocus(BOOL *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentIsKeyboardFocusable(BOOL *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentIsEnabled(BOOL *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentAutomationId(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentClassName(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentHelpText(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentCulture(int *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentIsControlElement(BOOL *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentIsContentElement(BOOL *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentNativeWindowHandle(UIA_HWND *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentItemType(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentIsOffscreen(BOOL *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentOrientation(int *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentFrameworkId(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentIsRequiredForForm(BOOL *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentItemStatus(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentBoundingRectangle(RECT *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentLabeledBy(IUIAutomationElement **retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentAriaRole(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentAriaProperties(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentIsDataValidForForm(BOOL *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentControllerFor(IUIAutomationElement **retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentDescribedBy(IUIAutomationElement **retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentFlowsTo(SAFEARRAY **retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_CurrentProviderDescription(BSTR *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetClickablePoint(POINT *pt, BOOL *gotClickable) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetCurrentPatternAs(PATTERNID patternId, REFIID riid, void **patternObject) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetCurrentPropertyValue(PROPERTYID propertyId, VARIANT *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetCurrentPropertyValueEx(PROPERTYID propertyId, BOOL ignoreDefaultValue, VARIANT *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetCachedPatternAs(PATTERNID patternId, REFIID riid, void **patternObject) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetCachedPropertyValue(PROPERTYID propertyId, VARIANT *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetCachedPropertyValueEx(PROPERTYID propertyId, BOOL ignoreDefaultValue, VARIANT *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetCachedNativeWindowHandle(UIA_HWND *retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetCachedClickablePoint(POINT *pt, BOOL *gotClickable) = 0;
    virtual HRESULT STDMETHODCALLTYPE FindFirst(enum TreeScope scope, IUIAutomationCondition *condition, IUIAutomationElement **found) = 0;
    virtual HRESULT STDMETHODCALLTYPE FindAll(enum TreeScope scope, IUIAutomationCondition *condition, IUnknown **retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE FindFirstBuildCache(enum TreeScope scope, IUIAutomationCondition *condition, IUnknown *cacheRequest, IUIAutomationElement **found) = 0;
    virtual HRESULT STDMETHODCALLTYPE FindAllBuildCache(enum TreeScope scope, IUIAutomationCondition *condition, IUnknown *cacheRequest, IUnknown **retVal) = 0;
    virtual HRESULT STDMETHODCALLTYPE BuildCache(IUnknown *cacheRequest) = 0;
};
#else
/* C vtable: only slots we use are correct; full layout would mirror C++ */
typedef struct IUIAutomationElement IUIAutomationElement;
typedef struct IUIAutomationElementVtbl IUIAutomationElementVtbl;
#endif

/*****************************************************************************
 * IUIAutomation (vtable order per Windows SDK IDL; methods we use)
 */
#if defined(__cplusplus) && !defined(CINTERFACE)
struct IUIAutomation : public IUnknown
{
    /* 与部分系统 DLL 顺序一致：BuildCache 在 GetRootElement 前 */
    virtual HRESULT STDMETHODCALLTYPE GetRootElementBuildCache(IUnknown *cacheRequest, IUIAutomationElement **root) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetRootElement(IUIAutomationElement **root) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetFocusedElement(IUIAutomationElement **element) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetFocusedElementBuildCache(IUnknown *cacheRequest, IUIAutomationElement **element) = 0;
    virtual HRESULT STDMETHODCALLTYPE ElementFromHandle(UIA_HWND hwnd, IUIAutomationElement **element) = 0;
    virtual HRESULT STDMETHODCALLTYPE ElementFromHandleBuildCache(UIA_HWND hwnd, IUnknown *cacheRequest, IUIAutomationElement **element) = 0;
    virtual HRESULT STDMETHODCALLTYPE ElementFromPoint(POINT pt, IUIAutomationElement **element) = 0;
    virtual HRESULT STDMETHODCALLTYPE ElementFromPointBuildCache(POINT pt, IUnknown *cacheRequest, IUIAutomationElement **element) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateCacheRequest(IUnknown **cacheRequest) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateTrueCondition(IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateFalseCondition(IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreatePropertyCondition(PROPERTYID propertyId, VARIANT value, IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreatePropertyConditionEx(PROPERTYID propertyId, VARIANT value, int flags, IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateAndCondition(IUIAutomationCondition *condition1, IUIAutomationCondition *condition2, IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateAndConditionFromArray(SAFEARRAY *conditions, IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateAndConditionFromNativeArray(IUIAutomationCondition **conditions, int conditionCount, IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateOrCondition(IUIAutomationCondition *condition1, IUIAutomationCondition *condition2, IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateOrConditionFromArray(SAFEARRAY *conditions, IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateOrConditionFromNativeArray(IUIAutomationCondition **conditions, int conditionCount, IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CreateNotCondition(IUIAutomationCondition *condition, IUIAutomationCondition **newCondition) = 0;
    virtual HRESULT STDMETHODCALLTYPE AddAutomationEventHandler(EVENTID eventId, IUIAutomationElement *element, int scope, IUnknown *cacheRequest, IUnknown *handler) = 0;
    virtual HRESULT STDMETHODCALLTYPE RemoveAutomationEventHandler(EVENTID eventId, IUIAutomationElement *element, IUnknown *handler) = 0;
    virtual HRESULT STDMETHODCALLTYPE AddPropertyChangedEventHandlerNativeArray(IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUIAutomationPropertyChangedEventHandler *handler, PROPERTYID *propertyIds, int propertyIdCount) = 0;
    virtual HRESULT STDMETHODCALLTYPE AddPropertyChangedEventHandler(IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUIAutomationPropertyChangedEventHandler *handler, SAFEARRAY *propertyArray) = 0;
    virtual HRESULT STDMETHODCALLTYPE RemovePropertyChangedEventHandler(IUIAutomationElement *element, IUIAutomationPropertyChangedEventHandler *handler) = 0;
    virtual HRESULT STDMETHODCALLTYPE AddStructureChangedEventHandler(IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUnknown *handler) = 0;
    virtual HRESULT STDMETHODCALLTYPE RemoveStructureChangedEventHandler(IUIAutomationElement *element, IUnknown *handler) = 0;
    virtual HRESULT STDMETHODCALLTYPE AddFocusChangedEventHandler(IUnknown *cacheRequest, IUIAutomationFocusChangedEventHandler *handler) = 0;
    virtual HRESULT STDMETHODCALLTYPE RemoveFocusChangedEventHandler(IUIAutomationFocusChangedEventHandler *handler) = 0;
    virtual HRESULT STDMETHODCALLTYPE RemoveAllEventHandlers(void) = 0;
    virtual HRESULT STDMETHODCALLTYPE AddAutomationPropertyChangedEventHandler(IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUIAutomationPropertyChangedEventHandler *handler, PROPERTYID *propertyIds, int propertyIdCount) = 0;
    virtual HRESULT STDMETHODCALLTYPE RemoveAutomationPropertyChangedEventHandler(IUIAutomationElement *element, IUIAutomationPropertyChangedEventHandler *handler) = 0;
    virtual HRESULT STDMETHODCALLTYPE AddStructureChangedEventHandlerNativeArray(IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUnknown *handler, int *runtimeIds, int runtimeIdCount) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_ControlViewWalker(IUIAutomationTreeWalker **walker) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_ContentViewWalker(IUIAutomationTreeWalker **walker) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_RawViewWalker(IUIAutomationTreeWalker **walker) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_RawViewCondition(IUIAutomationCondition **condition) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_ControlViewCondition(IUIAutomationCondition **condition) = 0;
    virtual HRESULT STDMETHODCALLTYPE get_ContentViewCondition(IUIAutomationCondition **condition) = 0;
    virtual HRESULT STDMETHODCALLTYPE CompareElements(IUIAutomationElement *el1, IUIAutomationElement *el2, BOOL *areSame) = 0;
    virtual HRESULT STDMETHODCALLTYPE CompareRuntimeIds(SAFEARRAY *runtimeId1, SAFEARRAY *runtimeId2, BOOL *areSame) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetProgrammaticName(PROPERTYID propertyId, BSTR *name) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetPatternProgrammaticName(PATTERNID patternId, BSTR *name) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetSupportedPatterns(SAFEARRAY **patternIds) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetSupportedProperties(SAFEARRAY **propertyIds) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetReservedMixedAttributeValue(IUnknown **reserved) = 0;
    virtual HRESULT STDMETHODCALLTYPE GetReservedNotSupportedValue(IUnknown **reserved) = 0;
};
#else
typedef struct IUIAutomationVtbl {
    HRESULT (STDMETHODCALLTYPE *QueryInterface)(IUIAutomation *This, REFIID riid, void **ppvObject);
    ULONG (STDMETHODCALLTYPE *AddRef)(IUIAutomation *This);
    ULONG (STDMETHODCALLTYPE *Release)(IUIAutomation *This);
    HRESULT (STDMETHODCALLTYPE *GetRootElementBuildCache)(IUIAutomation *This, IUnknown *cacheRequest, IUIAutomationElement **root);
    HRESULT (STDMETHODCALLTYPE *GetRootElement)(IUIAutomation *This, IUIAutomationElement **root);
    HRESULT (STDMETHODCALLTYPE *GetFocusedElement)(IUIAutomation *This, IUIAutomationElement **element);
    HRESULT (STDMETHODCALLTYPE *GetFocusedElementBuildCache)(IUIAutomation *This, IUnknown *cacheRequest, IUIAutomationElement **element);
    HRESULT (STDMETHODCALLTYPE *ElementFromHandle)(IUIAutomation *This, UIA_HWND hwnd, IUIAutomationElement **element);
    HRESULT (STDMETHODCALLTYPE *ElementFromHandleBuildCache)(IUIAutomation *This, UIA_HWND hwnd, IUnknown *cacheRequest, IUIAutomationElement **element);
    HRESULT (STDMETHODCALLTYPE *ElementFromPoint)(IUIAutomation *This, POINT pt, IUIAutomationElement **element);
    HRESULT (STDMETHODCALLTYPE *ElementFromPointBuildCache)(IUIAutomation *This, POINT pt, IUnknown *cacheRequest, IUIAutomationElement **element);
    HRESULT (STDMETHODCALLTYPE *CreateCacheRequest)(IUIAutomation *This, IUnknown **cacheRequest);
    HRESULT (STDMETHODCALLTYPE *CreateTrueCondition)(IUIAutomation *This, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreateFalseCondition)(IUIAutomation *This, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreatePropertyCondition)(IUIAutomation *This, PROPERTYID propertyId, VARIANT value, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreatePropertyConditionEx)(IUIAutomation *This, PROPERTYID propertyId, VARIANT value, int flags, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreateAndCondition)(IUIAutomation *This, IUIAutomationCondition *c1, IUIAutomationCondition *c2, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreateAndConditionFromArray)(IUIAutomation *This, SAFEARRAY *conditions, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreateAndConditionFromNativeArray)(IUIAutomation *This, IUIAutomationCondition **conditions, int count, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreateOrCondition)(IUIAutomation *This, IUIAutomationCondition *c1, IUIAutomationCondition *c2, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreateOrConditionFromArray)(IUIAutomation *This, SAFEARRAY *conditions, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreateOrConditionFromNativeArray)(IUIAutomation *This, IUIAutomationCondition **conditions, int count, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *CreateNotCondition)(IUIAutomation *This, IUIAutomationCondition *condition, IUIAutomationCondition **newCondition);
    HRESULT (STDMETHODCALLTYPE *AddAutomationEventHandler)(IUIAutomation *This, EVENTID eventId, IUIAutomationElement *element, int scope, IUnknown *cacheRequest, IUnknown *handler);
    HRESULT (STDMETHODCALLTYPE *RemoveAutomationEventHandler)(IUIAutomation *This, EVENTID eventId, IUIAutomationElement *element, IUnknown *handler);
    HRESULT (STDMETHODCALLTYPE *AddPropertyChangedEventHandlerNativeArray)(IUIAutomation *This, IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUIAutomationPropertyChangedEventHandler *handler, PROPERTYID *propertyIds, int propertyIdCount);
    HRESULT (STDMETHODCALLTYPE *AddPropertyChangedEventHandler)(IUIAutomation *This, IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUIAutomationPropertyChangedEventHandler *handler, SAFEARRAY *propertyArray);
    HRESULT (STDMETHODCALLTYPE *RemovePropertyChangedEventHandler)(IUIAutomation *This, IUIAutomationElement *element, IUIAutomationPropertyChangedEventHandler *handler);
    HRESULT (STDMETHODCALLTYPE *AddStructureChangedEventHandler)(IUIAutomation *This, IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUnknown *handler);
    HRESULT (STDMETHODCALLTYPE *RemoveStructureChangedEventHandler)(IUIAutomation *This, IUIAutomationElement *element, IUnknown *handler);
    HRESULT (STDMETHODCALLTYPE *AddFocusChangedEventHandler)(IUIAutomation *This, IUnknown *cacheRequest, IUIAutomationFocusChangedEventHandler *handler);
    HRESULT (STDMETHODCALLTYPE *RemoveFocusChangedEventHandler)(IUIAutomation *This, IUIAutomationFocusChangedEventHandler *handler);
    HRESULT (STDMETHODCALLTYPE *RemoveAllEventHandlers)(IUIAutomation *This);
    HRESULT (STDMETHODCALLTYPE *AddAutomationPropertyChangedEventHandler)(IUIAutomation *This, IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUIAutomationPropertyChangedEventHandler *handler, PROPERTYID *propertyIds, int propertyIdCount);
    HRESULT (STDMETHODCALLTYPE *RemoveAutomationPropertyChangedEventHandler)(IUIAutomation *This, IUIAutomationElement *element, IUIAutomationPropertyChangedEventHandler *handler);
    HRESULT (STDMETHODCALLTYPE *AddStructureChangedEventHandlerNativeArray)(IUIAutomation *This, IUIAutomationElement *element, enum TreeScope scope, IUnknown *cacheRequest, IUnknown *handler, int *runtimeIds, int runtimeIdCount);
    HRESULT (STDMETHODCALLTYPE *get_ControlViewWalker)(IUIAutomation *This, IUIAutomationTreeWalker **walker);
    HRESULT (STDMETHODCALLTYPE *get_ContentViewWalker)(IUIAutomation *This, IUIAutomationTreeWalker **walker);
    HRESULT (STDMETHODCALLTYPE *get_RawViewWalker)(IUIAutomation *This, IUIAutomationTreeWalker **walker);
    HRESULT (STDMETHODCALLTYPE *get_RawViewCondition)(IUIAutomation *This, IUIAutomationCondition **condition);
    HRESULT (STDMETHODCALLTYPE *get_ControlViewCondition)(IUIAutomation *This, IUIAutomationCondition **condition);
    HRESULT (STDMETHODCALLTYPE *get_ContentViewCondition)(IUIAutomation *This, IUIAutomationCondition **condition);
    HRESULT (STDMETHODCALLTYPE *CompareElements)(IUIAutomation *This, IUIAutomationElement *el1, IUIAutomationElement *el2, BOOL *areSame);
    HRESULT (STDMETHODCALLTYPE *CompareRuntimeIds)(IUIAutomation *This, SAFEARRAY *runtimeId1, SAFEARRAY *runtimeId2, BOOL *areSame);
    HRESULT (STDMETHODCALLTYPE *GetProgrammaticName)(IUIAutomation *This, PROPERTYID propertyId, BSTR *name);
    HRESULT (STDMETHODCALLTYPE *GetPatternProgrammaticName)(IUIAutomation *This, PATTERNID patternId, BSTR *name);
    HRESULT (STDMETHODCALLTYPE *GetSupportedPatterns)(IUIAutomation *This, SAFEARRAY **patternIds);
    HRESULT (STDMETHODCALLTYPE *GetSupportedProperties)(IUIAutomation *This, SAFEARRAY **propertyIds);
    HRESULT (STDMETHODCALLTYPE *GetReservedMixedAttributeValue)(IUIAutomation *This, IUnknown **reserved);
    HRESULT (STDMETHODCALLTYPE *GetReservedNotSupportedValue)(IUIAutomation *This, IUnknown **reserved);
} IUIAutomationVtbl;
struct IUIAutomation { IUIAutomationVtbl *lpVtbl; };
#endif

#endif /* __IUIAutomation_INTERFACE_DEFINED__ */

#ifdef __cplusplus
}
#endif

#endif /* QTSPY_UIA_CLIENT_UIAUTOMATIONCLIENT_H */
