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

DOGGEDNESS_DEFAULT = 2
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
        if not quiet: printPartialLine('  Adjusting from %d...' % threshold)
        for threshOffset in range(4, min(threshold, 255-threshold)*3//4, 4):
            if not quiet: printPartialLine('±%d ' % threshOffset)
            thresholdF, preppedImg = cv2.threshold(biggerImg, threshold+threshOffset, 255, cv2.THRESH_BINARY)
            codes = tryDecode(preppedImg)
            if codes: break
            thresholdF, preppedImg = cv2.threshold(biggerImg, threshold-threshOffset, 255, cv2.THRESH_BINARY)
            codes = tryDecode(preppedImg)
            if codes: break
        else:
            if not quiet: print('nope.')
    if codes:
        printPartialLine('*%.0f* ' % thresholdF if thresholdF else '*only zoom needed* ')
        if not quiet: print('found %d.' % len(codes))
    return codes

def tryRotations(img, dontEverGiveUpMySon=False):
    printPartialLine('  Trying rot+zoom+thresh...' if dontEverGiveUpMySon else '  Trying rotating...')
    for angle in range(2, 90, 2):
        printPartialLine('%d ' % angle)
        tweak = cv2.getRotationMatrix2D((boxPix//2, boxPix//2), angle, 1)
        spunImg = cv2.warpAffine(img, tweak, (boxPix, boxPix))
        codes = tryDecode(spunImg)
        if codes: break
        elif dontEverGiveUpMySon:
            codes = tryZoomThresh(spunImg, quiet=True)
            if codes: break
    else: print('nope.')
    if codes: print('found %d.' % len(codes))
    return codes

def decode(img, doggedness=None):
    if doggedness is None: doggedness = DOGGEDNESS_DEFAULT
    codes = tryDecode(img)
    if not codes:
        print('Failed to decode raw image.')
        if doggedness > 0: codes = tryZoomThresh(img)
    if not codes and doggedness > 1:
        codes = tryRotations(img)
    if not codes and doggedness > 2:
        codes = tryRotations(img, dontEverGiveUpMySon=True)
    return codes

def decodePlate(plateImg, doggedness=None):
    if not plateImg.shape or len(plateImg.shape) != 2: raise TypeError('OpenCV grayscale image expected. Pass cv2.IMREAD_GRAYSCALE to cv2.imread().')
    height, width = plateImg.shape
    assert(height > 3.1*DPI and width > 4.9*DPI)
    plateCodes = {}
    rackCodeX = width - int((127.76 - 6.625 + boxMM/2) * pixPerMM)
    rackCodes = set()
    for rackCodeY in (int((y - boxMM/2) * pixPerMM) for y in(11.125, 85.48-11.125)):
        printPartialLine('\rChecking for rack code at %s......' % str((rackCodeY, rackCodeX)))
        boxImg = plateImg[rackCodeY:rackCodeY+boxPix, rackCodeX:rackCodeX+boxPix]
        rackCodes.update(decode(boxImg, 1 if doggedness is None else doggedness))
    print('\rChecking for rack codes done.               ')
    plateCodes['rack'] = rackCodes.pop() if len(rackCodes) == 1 else None
    if len(rackCodes) > 1: print('Found MULTIPLE rack codes:', rackCodes)
    verStart = int((11.24 - boxMM/2) * pixPerMM)
    horStart = width - int((14.38 + boxMM/2) * pixPerMM)
    for yi in range(8):
        row = chr(ord('A')+yi)
        plateCodes[row] = {}
        y = verStart + int(yi * 9 * pixPerMM)
        for xi in range(12):
            col = 1 + xi
            x = horStart - int(xi * 9 * pixPerMM)
            printPartialLine('\rChecking for tube at %s%d...' % (row, col))
            codes = decode(plateImg[y:y+boxPix, x:x+boxPix], doggedness)
            plateCodes[row][col] = codes[0] if len(codes) == 1 else None
            if len(codes) > 1: print('Found MULTIPLE codes on tube %s%d:' % (row,col), codes)
    print('\rChecking for tubes done.   ')
    return plateCodes

if __name__ == '__main__':
    for k, v in decodePlate(cv2.imread('image.png',cv2.IMREAD_GRAYSCALE)).items(): print(k,v)