LOCAL_PATH := $(call my-dir)
include $(CLEAR_VARS)
LOCAL_MODULE    := ecos
LOCAL_SRC_FILES := ecos.c
LOCAL_CFLAGS    := -Wall -Wextra -Werror -Wno-unused-parameter
LOCAL_LDLIBS    := -ljnigraphics -llog -ldl
include $(BUILD_SHARED_LIBRARY)
