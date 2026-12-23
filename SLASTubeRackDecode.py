#!/usr/bin/env python

import os.path, cv2

try:
    import zxingcpp
except ModuleNotFoundError:
    zxingcpp = None

try:
    from pylibdmtx import pylibdmtx
except ModuleNotFoundError:
    pylibdmtx = None

assert(zxingcpp or pylibdmtx)

DEBUG = True
DPI = 600
pixPerMM = DPI / 25.4
boxMM = 7.0
boxPix = int(boxMM * pixPerMM)

def tryDecode(img):
    codes = []
    code = ''
    if zxingcpp:
        codes = zxingcpp.read_barcodes(img, formats=zxingcpp.BarcodeFormat.DataMatrix)
        if codes: code = codes[0].text
    if not codes and pylibdmtx:
        codes = pylibdmtx.decode(img)
        if codes: code = str(codes[0].data, encoding='ascii')
    return len(codes), code if len(codes) == 1 else None

def decodePlate(plateImg):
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
            if not code:
                for angle in range(2, 90, 2):
                    tweak = cv2.getRotationMatrix2D((boxPix//2, boxPix//2), angle, 1)
                    spunImg = cv2.warpAffine(boxImg, tweak, (boxPix, boxPix))
                    codeCount, code = tryDecode(spunImg)
                    cv2.imwrite('.\\images_processed\\{:04d}-{:04d}-{:02d}.png'.format(y,x,angle),spunImg)
                    if code:
                        print(y,x,angle)
                        break
            plateCodes[row][col] = code
            #_, preppedImg = cv2.threshold(cv2.resize(cv2.GaussianBlur(boxImg, (3, 3), 0), None, fx=3, fy=3), 80, 255, cv2.THRESH_BINARY)
            #plateCodes[row][col] = tryDecode(preppedImg)[1]
            #cv2.imwrite('.\\images_processed\\{:04d}-{:04d}.png'.format(y,x),boxImg)
    return plateCodes

if __name__ == '__main__':
    for k, v in decodePlate(cv2.imread('.\\rotated-600.png',cv2.IMREAD_GRAYSCALE)).items(): print(k,v)