#!/usr/bin/env python3
"""Dimension-based assembly schematic, independent of the Blender render."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'reports/chassis/2026-10-09/unified_skeleton_v2'
TEAL='#b8d7dc'
RED='#d83926'
ORANGE='#f2a52a'
PURPLE='#8d4fc2'
BLUE='#219abb'
DARK='#20333f'


def rect(ax,xy,size,face,edge=DARK,**kwargs):
    ax.add_patch(Rectangle(xy,*size,facecolor=face,edgecolor=edge,linewidth=1.4,**kwargs))


def note(ax,text,position,target,color=DARK,align='left'):
    ax.annotate(text,xy=target,xytext=position,ha=align,va='center',fontsize=10,
                color=color,fontweight='medium',
                bbox=dict(boxstyle='round,pad=.4',fc='white',ec=color,lw=1.1),
                arrowprops=dict(arrowstyle='->',color=color,lw=1.4,connectionstyle='arc3,rad=.08'))


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    fig,(top,side)=plt.subplots(1,2,figsize=(17,8),gridspec_kw={'width_ratios':[1.1,1]})
    fig.patch.set_facecolor('#f5f7fa')
    for ax in (top,side):
        ax.set_aspect('equal')
        ax.axis('off')
    fig.suptitle('ONE-PIECE CHASSIS — WHERE THE PARTS GO',fontsize=20,fontweight='bold',color=DARK,y=.96)
    top.set_title('TOP VIEW  •  rear at left, front at right',fontsize=12,color=DARK,pad=13)
    rect(top,(-70,-60),(140,120),TEAL)
    rect(top,(-112,-20),(52,40),TEAL)
    for sign in (-1,1):
        top.add_patch(Polygon([(-69.5,sign*19.5),(-87.5,sign*19.5),(-69.5,sign*37.5)],
                              facecolor=ORANGE,edgecolor=DARK))
    for y in (-71,71):
        rect(top,(-33.5,y-10),(67,20),'#3a4047',edge='#111820')
        rect(top,(-20,y-10),(40,20),ORANGE)
    for y in (-45,45):
        rect(top,(-42,y-11),(53,22),'none',edge='#86631e',linestyle='--')
    rect(top,(-55,-25.5),(54,51),BLUE)
    rect(top,(13,-14),(50,28),BLUE)
    # Dashed footprint is below the pad; the orange triangles are printed braces.
    top.add_patch(Circle((-90,0),28.5,fill=False,edgecolor=RED,linestyle=':',linewidth=1))
    rect(top,(-109,-16),(38,32),'#ffd2ca',edge=RED,linestyle='--')
    rect(top,(-114.2,-6),(25.4,12),RED,edge=RED)
    for yy in (-38,38):
        rect(top,(28,yy-2),(42,4),TEAL)
        rect(top,(30,yy-2),(14,4),ORANGE)
        rect(top,(54,yy-2),(14,4),ORANGE)
    rect(top,(66,-40),(4,80),TEAL)
    rect(top,(32,-35),(34,70),'#e4d7ef',edge=PURPLE,linestyle='--')
    top.plot([60,60],[-25,25],color=PURPLE,lw=4)
    top.annotate('',xy=(99,0),xytext=(74,0),arrowprops=dict(arrowstyle='->',color=DARK,lw=1.8))
    top.text(85,8,'FRONT',ha='center',va='bottom',color=DARK,fontsize=10)
    note(top,'1  REAR SUPPORT WHEEL\nUnder the projecting rear pad',(-148,72),(-90,0),RED)
    note(top,'2  DRIVE WHEELS\nMotors sit below the deck',(-85,110),(-4,71))
    note(top,'3  BATTERY BAYS\nInsert the packs from above',(-147,-92),(-28,0),BLUE)
    note(top,'4  FRONT LINE SENSOR\nBelow the low front frame',(12,-99),(52,-30),PURPLE)
    note(top,'5  ESP32 + DRIVER\nTape onto the top deck',(23,105),(40,48),'#287942')
    top.set_xlim(-158,112)
    top.set_ylim(-120,128)
    side.set_title('SIDE VIEW  •  all three wheels touch the floor',fontsize=12,color=DARK,pad=13)
    side.plot([-135,91],[0,0],color='#637481',lw=2)
    side.text(82,-4,'FLOOR',ha='right',va='top',fontsize=9,color='#637481')
    rect(side,(-70,47),(140,3),TEAL)
    rect(side,(-112,47),(52,3),TEAL)
    rect(side,(-111,35),(42,3),TEAL)
    rect(side,(-112,37.8),(52,9.2),TEAL)
    rect(side,(-57,31),(58,16),TEAL)
    rect(side,(11,28.5),(54,18.5),TEAL)
    rect(side,(-42,24.1),(53,18.8),ORANGE)
    side.add_patch(Circle((0,33.5),33.5,facecolor='none',edgecolor='#232a31',linewidth=2.5))
    side.add_patch(Circle((0,33.5),3.5,facecolor='#232a31'))
    for x,sign in [(30,1),(68,-1)]:
        rect(side,(x-2,15),(4,32),TEAL)
        for z,dz in [(47.2,-12),(17.7,12)]:
            side.add_patch(Polygon([(x,z),(x+sign*14,z),(x,z+dz)],facecolor=ORANGE,edgecolor=DARK,lw=.8))
    rect(side,(28,15),(42,3),TEAL)
    rect(side,(32,13.4),(34,1.6),PURPLE,edge=PURPLE)
    rect(side,(57.5,3),(5,10.4),PURPLE,edge=PURPLE)
    rect(side,(-109,33.5),(38,1.5),'#cbd0d7',edge=RED)
    rect(side,(-99,30.5),(18,3),'#b5bec8')
    rect(side,(-105.5,12.5),(8,18),'#b5bec8')
    side.add_patch(Circle((-101.5,12.7),12.7,facecolor=RED,edgecolor='#9a2116',linewidth=1.5))
    side.add_patch(Circle((-101.5,12.7),2,facecolor='#444c57'))
    note(side,'Metal plate flat against\nthe UNDERSIDE of the rear pad',(-135,91),(-90,34.25),RED)
    note(side,'Right-angle triangular braces\nare part of the same print',(-25,85),(62,41), '#9a630d')
    note(side,'Line sensor faces DOWN\nAdjust optical gap to about 3 mm',(87,-22),(60,7),PURPLE,align='right')
    side.annotate('',xy=(-124,35),xytext=(-124,0),arrowprops=dict(arrowstyle='<->',color=RED,lw=1.4))
    side.text(-129,17.5,'35 mm*',ha='right',va='center',color=RED,fontsize=10,rotation=90)
    side.text(-120,-15,'*Nominal wheel mounting height from the earlier design.\nMatch the actual wheel so the chassis sits level.',fontsize=9,color=DARK,ha='left',va='top')
    side.text(-120,-45,'Red = rear support wheel    Orange = braces / motor\nTeal = printed skeleton    Purple = sensor',fontsize=10,color=DARK,ha='left',va='top')
    side.set_xlim(-144,96)
    side.set_ylim(-62,110)
    fig.text(.5,.035,'Assembly orientation shown. The STL is already upside down for printing. Purchased parts are illustrative and excluded from the STL.',
             ha='center',fontsize=10,color=DARK)
    fig.subplots_adjust(left=.035,right=.985,bottom=.13,top=.86,wspace=.08)
    for ext in ('png','pdf','svg'):
        fig.savefig(OUT/('assembly_placement_guide.'+ext),dpi=180,facecolor=fig.get_facecolor())
    plt.close(fig)
    print(OUT/'assembly_placement_guide.png')


if __name__=='__main__':
    main()
