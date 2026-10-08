import numpy as np
import pytest
from meshmerize_core.qtr_emulator import QTREmulator, LINE, LEFT, RIGHT, WIDE

def test_center_line_and_steering_sign():
    qtr=QTREmulator()
    image=np.zeros((120,160,3),dtype=np.uint8)
    image[:,65:95]=255
    sample=qtr.observe(image)
    assert sample.flags & LINE and abs(sample.error)<.03
    assert not sample.flags & (LEFT|RIGHT|WIDE)
    image[:]=0;image[:,43:73]=255
    sample=qtr.observe(image)
    assert sample.error>0 and not sample.flags & LEFT
    image[:]=0;image[:,87:117]=255
    assert qtr.observe(image).error<0

def test_cross_is_only_candidate_and_no_image_memory():
    qtr=QTREmulator()
    image=np.zeros((120,160,3),dtype=np.uint8)
    image[:,65:95]=255;image[50:70,:]=255
    sample=qtr.observe(image)
    assert sample.flags & LEFT and sample.flags & RIGHT and not sample.flags & WIDE
    for _ in range(50):assert qtr.observe(image)==sample
    assert qtr.observe(np.full_like(image,255)).flags & WIDE
    assert qtr.observe(np.zeros_like(image)).flags==0
    assert qtr.observe(np.full_like(image,100)).flags==0 # uniform grey is no tape evidence

def test_invalid_images_and_calibration():
    for image in (None,np.zeros((1,1,3),dtype=np.uint8),np.zeros((120,160)),np.zeros((120,160,4),dtype=np.uint8)):
        with pytest.raises(ValueError):QTREmulator().observe(image)
    with pytest.raises(ValueError):QTREmulator(black_level=190,white_level=190)
