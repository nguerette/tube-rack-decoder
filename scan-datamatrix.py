#!/usr/bin/env python

import argparse, cv2, SLASTubeRackDecode

parser = argparse.ArgumentParser(description='Decodes individual 2D barcodes from the bottom of 96 sample storage tubes in a SLAS format rack, such as Azenta FluidX and Micronic brands.')
parser.add_argument('imageFilename')
parser.add_argument('-d', '--doggedness', type=int, default=SLASTubeRackDecode.DOGGEDNESS_DEFAULT)
args = parser.parse_args()

plateImage = cv2.imread(args.imageFilename, cv2.IMREAD_GRAYSCALE)
plateCodes = SLASTubeRackDecode.decodePlate(plateImage, args.doggedness)
for k, v in plateCodes.items(): print(k,v)
