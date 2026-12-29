cmake_minimum_required(VERSION 3.22.1)
project(procad_dwg C)

if(NOT ANDROID OR NOT ANDROID_ABI STREQUAL "arm64-v8a")
  message(FATAL_ERROR "Pro CAD DWG bridge currently supports Android arm64-v8a only")
endif()

set(LIBREDWG_ROOT "" CACHE PATH "LibreDWG source checkout")
set(LIBREDWG_BUILD "" CACHE PATH "LibreDWG CMake build directory")
if(NOT EXISTS "${LIBREDWG_BUILD}/libredwg.a")
  message(FATAL_ERROR "Missing LibreDWG static archive: ${LIBREDWG_BUILD}/libredwg.a")
endif()
if(NOT EXISTS "${LIBREDWG_BUILD}/src/config.h")
  message(FATAL_ERROR "Missing generated LibreDWG config.h")
endif()

add_library(redwg_static STATIC IMPORTED GLOBAL)
set_target_properties(redwg_static PROPERTIES
  IMPORTED_LOCATION "${LIBREDWG_BUILD}/libredwg.a")

add_library(procad_dwg SHARED android_dwg_bridge.c)
target_include_directories(procad_dwg PRIVATE
  "${LIBREDWG_ROOT}/include"
  "${LIBREDWG_ROOT}/src"
  "${LIBREDWG_BUILD}/src")
target_compile_options(procad_dwg PRIVATE -Wall -Wextra)
find_library(log-lib log)
find_library(m-lib m)
target_link_libraries(procad_dwg PRIVATE redwg_static ${log-lib} ${m-lib})
