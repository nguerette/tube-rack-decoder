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
    #TODO look through results and throw out empty strings before deciding if another is valid
    if zxingcpp:
        codes = zxingcpp.read_barcodes(img, formats=zxingcpp.BarcodeFormat.DataMatrix)
        if codes: code = codes[0].text
    if not codes and pylibdmtx:
        codes = pylibdmtx.decode(img)
        if codes: code = str(codes[0].data, encoding='ascii')
    return len(codes), code if len(codes) == 1 else None

def tryZoomThresh(img, quiet=False):
    thresholdF = 0.0
    if not quiet: printPartialLine('  Trying zooming in...')
    biggerImg = cv2.resize(img, None, fx=3, fy=3)
    codeCount, code = tryDecode(biggerImg)
    if not codeCount:
        if not quiet: printPartialLine('thresholding...')
        thresholdF, preppedImg = cv2.threshold(biggerImg, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        threshold = int(thresholdF)
        codeCount, code = tryDecode(preppedImg)
    if not codeCount:
        if not quiet: print('nope.')
        if not quiet: printPartialLine('  Adjusting from {:d}...'.format(threshold))
        for threshOffset in range(4, min(threshold, 255-threshold)*3//4, 4):
            if not quiet: printPartialLine('±{:d} '.format(threshOffset))
            thresholdF, preppedImg = cv2.threshold(biggerImg, threshold+threshOffset, 255, cv2.THRESH_BINARY)
            codeCount, code = tryDecode(preppedImg)
            if codeCount: break
            thresholdF, preppedImg = cv2.threshold(biggerImg, threshold-threshOffset, 255, cv2.THRESH_BINARY)
            codeCount, code = tryDecode(preppedImg)
            if codeCount: break
        else:
            if not quiet: print('nope.')
    if codeCount:
        printPartialLine('*{:.0f}* '.format(thresholdF) if thresholdF else '*only zoom needed* ')
        if not quiet: print('found {:d}.'.format(codeCount))
    return codeCount, code

def tryRotations(img, dontEverGiveUpMySon=False):
    printPartialLine('  Trying rot+zoom+thresh...' if dontEverGiveUpMySon else '  Trying rotating...')
    for angle in range(2, 90, 2):
        printPartialLine('{:d} '.format(angle))
        tweak = cv2.getRotationMatrix2D((boxPix//2, boxPix//2), angle, 1)
        spunImg = cv2.warpAffine(img, tweak, (boxPix, boxPix))
        codeCount, code = tryDecode(spunImg)
        if codeCount: break
        elif dontEverGiveUpMySon:
            codeCount, code = tryZoomThresh(spunImg, quiet=True)
            if codeCount: break
    else: print('nope.')
    if codeCount: print('found {:d}.'.format(codeCount))
    return codeCount, code

def decodePlate(plateImg): #TODO: dogged=True option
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
            codeCount, code = tryDecode(boxImg)
            if not codeCount:
                print('Failed to decode raw image from tube {:s}{:d}.'.format(row,col))
                codeCount, code = tryRotations(boxImg)
            if not codeCount:
                codeCount, code = tryZoomThresh(boxImg)
            if not codeCount:
                codeCount, code = tryRotations(boxImg, dontEverGiveUpMySon=True)
            if codeCount > 1: print('Found MULTIPLE codes on tube {:s}{:d}.'.format(row,col))
            plateCodes[row][col] = code
    return plateCodes

if __name__ == '__main__':
    for k, v in decodePlate(cv2.imread('.\\rotated-600.png',cv2.IMREAD_GRAYSCALE)).items(): print(k,v)