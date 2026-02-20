/* Single translation unit to define UIA Client GUIDs (CLSID_CUIAutomation, IID_*) for MinGW. */
#define INITGUID
#include "UIAutomationClient.h"

/* MinGW 有时只声明 IID_IUnknown 不提供定义，导致 undefined reference；在此提供一次定义。 */
#if defined(__MINGW32__) || defined(__MINGW64__)
extern "C" const IID IID_IUnknown = { 0x00000000, 0x0000, 0x0000, { 0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46 } };
#endif
