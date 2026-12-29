/*
 * Pro CAD Android JNI bridge for LibreDWG.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 *
 * Operation 0: DWG -> DXF
 * Operation 1: DXF -> DWG
 *
 * This bridge deliberately performs format conversion only. The Flutter CAD
 * editor remains responsible for editing the intermediate DXF document.
 */
#include <jni.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "dwg.h"

#define PROCAD_OK 0
#define PROCAD_BAD_ARGUMENT 10
#define PROCAD_READ_FAILED 11
#define PROCAD_WRITE_FAILED 12

static jstring result_message(JNIEnv *env, int code) {
  const char *message = "Unknown native error";
  switch (code) {
    case PROCAD_OK: message = "OK"; break;
    case PROCAD_BAD_ARGUMENT: message = "Invalid conversion arguments"; break;
    case PROCAD_READ_FAILED: message = "LibreDWG could not read the input file"; break;
    case PROCAD_WRITE_FAILED: message = "LibreDWG could not write the output file"; break;
  }
  return (*env)->NewStringUTF(env, message);
}

JNIEXPORT jstring JNICALL
Java_com_harmanibike_tatacad_DwgBridge_nativeConvert(
    JNIEnv *env, jclass clazz, jint operation,
    jstring input_path, jstring output_path) {
  (void)clazz;
  if (input_path == NULL || output_path == NULL ||
      (operation != 0 && operation != 1)) {
    return result_message(env, PROCAD_BAD_ARGUMENT);
  }

  const char *input = (*env)->GetStringUTFChars(env, input_path, NULL);
  if (input == NULL) return result_message(env, PROCAD_BAD_ARGUMENT);

  const char *output = (*env)->GetStringUTFChars(env, output_path, NULL);
  if (output == NULL) {
    (*env)->ReleaseStringUTFChars(env, input_path, input);
    return result_message(env, PROCAD_BAD_ARGUMENT);
  }

  Dwg_Data drawing;
  memset(&drawing, 0, sizeof(drawing));

  int read_status;
  int result_code;
  if (operation == 0) {
    read_status = dwg_read_file(input, &drawing);
    /*
     * LibreDWG returns an error bitmask, not a boolean. Non-critical
     * warnings can still leave a usable drawing. Treat only critical
     * errors as a failed DWG read.
     */
    result_code = read_status >= DWG_ERR_CRITICAL
                      ? PROCAD_READ_FAILED
                      : PROCAD_OK;
    if (result_code == PROCAD_OK &&
        dxf_write_file(output, &drawing, 0) != 0) {
      result_code = PROCAD_WRITE_FAILED;
    }
  } else {
    read_status = dxf_read_file(input, &drawing);
    result_code = read_status == 0 ? PROCAD_OK : PROCAD_READ_FAILED;
    if (read_status == 0 && dwg_write_file(output, &drawing) != 0) {
      result_code = PROCAD_WRITE_FAILED;
    }
  }

  dwg_free(&drawing);
  (*env)->ReleaseStringUTFChars(env, output_path, output);
  (*env)->ReleaseStringUTFChars(env, input_path, input);

  return result_message(env, result_code);
}
