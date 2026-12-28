#!/usr/bin/env python

import os.path, sys, cv2

try:
    import zxingcpp
except ModuleNotFoundError:
    zxingcpp = None

try:
    from pylibdmtx import pylibdmtx
except ModuleNotFoundError:
    pylibdmtx = None

assert(zxingcpp or pylibdmtx)

DEBUG = False
DPI = 600
pixPerMM = DPI / 25.4
boxMM = 7.0
boxPix = int(boxMM * pixPerMM)

def printPartialLine(s):
    sys.stdout.write(s)
    sys.stdout.flush()

def tryDecode(img):
    codes = []
    code = None
    # assume empty string is false positive (seen once from pylibdmtx on empty tube location)
    if zxingcpp:
        zcodes = zxingcpp.read_barcodes(img, formats=zxingcpp.BarcodeFormat.DataMatrix)
        codes = [c.text for c in zcodes if c.text]
    if not codes and pylibdmtx:
        lcodes = pylibdmtx.decode(img)
        codes = [str(c.data, encoding='ascii') for c in lcodes if c.data]
    return codes

def tryZoomThresh(img, quiet=False):
    thresholdF = 0.0
    if not quiet: printPartialLine('  Trying zooming in...')
    biggerImg = cv2.resize(img, None, fx=3, fy=3)
    codes = tryDecode(biggerImg)
    if not codes:
        if not quiet: printPartialLine('thresholding...')
        thresholdF, preppedImg = cv2.threshold(biggerImg, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        threshold = int(thresholdF)
        codes = tryDecode(preppedImg)
    if not codes:
        if not quiet: print('nope.')
        if not quiet: printPartialLine('  Adjusting from {:d}...'.format(threshold))
        for threshOffset in range(4, min(threshold, 255-threshold)*3//4, 4):
            if not quiet: printPartialLine('±{:d} '.format(threshOffset))
            thresholdF, preppedImg = cv2.threshold(biggerImg, threshold+threshOffset, 255, cv2.THRESH_BINARY)
            codes = tryDecode(preppedImg)
            if codes: break
            thresholdF, preppedImg = cv2.threshold(biggerImg, threshold-threshOffset, 255, cv2.THRESH_BINARY)
            codes = tryDecode(preppedImg)
            if codes: break
        else:
            if not quiet: print('nope.')
    if codes:
        printPartialLine('*{:.0f}* '.format(thresholdF) if thresholdF else '*only zoom needed* ')
        if not quiet: print('found {:d}.'.format(len(codes)))
    return codes

def tryRotations(img, dontEverGiveUpMySon=False):
    printPartialLine('  Trying rot+zoom+thresh...' if dontEverGiveUpMySon else '  Trying rotating...')
    for angle in range(2, 90, 2):
        printPartialLine('{:d} '.format(angle))
        tweak = cv2.getRotationMatrix2D((boxPix//2, boxPix//2), angle, 1)
        spunImg = cv2.warpAffine(img, tweak, (boxPix, boxPix))
        codes = tryDecode(spunImg)
        if codes: break
        elif dontEverGiveUpMySon:
            codes = tryZoomThresh(spunImg, quiet=True)
            if codes: break
    else: print('nope.')
    if codes: print('found {:d}.'.format(len(codes)))
    return codes

def decodePlate(plateImg, doggedness=2):
    height, width = plateImg.shape
    assert(height > 1820 and width > 2900)
    verStart = int((11.24 - boxMM/2) * pixPerMM)
    horStart = width - int((14.38 + boxMM/2) * pixPerMM)
    plateCodes = {}
    for yi in range(8):
        row = chr(ord('A')+yi)
        plateCodes[row] = {}
        y = verStart + int(yi * 9 * pixPerMM)
        for xi in range(12):
            col = 1 + xi
            x = horStart - int(xi * 9 * pixPerMM)
            boxImg = plateImg[y:y+boxPix, x:x+boxPix]
            codes = tryDecode(boxImg)
            if not codes:
                print('Failed to decode raw image from tube {:s}{:d}.'.format(row,col))
                if doggedness > 0: codes = tryZoomThresh(boxImg)
            if not codes and doggedness > 1:
                codes = tryRotations(boxImg)
            if not codes and doggedness > 2:
                codes = tryRotations(boxImg, dontEverGiveUpMySon=True)
            plateCodes[row][col] = codes[0] if len(codes) == 1 else None
            if len(codes) > 1: print('Found MULTIPLE codes on tube {:s}{:d}.'.format(row,col))
    return plateCodes

if __name__ == '__main__':
    for k, v in decodePlate(cv2.imread('.\\rotated-600.png',cv2.IMREAD_GRAYSCALE)).items(): print(k,v)