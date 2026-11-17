ImpulsiveBurn (Version BETA)
************************
Author: Dan CaJacob
	  dan.cajacob@gmail.com

Orbiter Version: 060504
	May be back compatible one version...

INTRODUCTION
************
This Plugin provides the user with the capability to make impulsive burns.  The advantage 
here is for the student and new users learning how spacecflight and orbital mechanics 
works.  Beginner textbooks refer to a simplification called impulsive burns, typically 
in conjunction with Hohmann Transfers - which just means that the burn occurs in an 
infinitesimal amount of time - essentially 0 burn time, but you still get the delta-v!

 
INSTALLATION
************
To install, simply unzip into your Orbiter directory.  Then, activate the module
"ImpulsiveBurn" under the Modules tab of the Launchpad.


OPERATION
*********
Operating the ImpulsiveBurn Plugin is very simple.  Simply activate it from the "Custom" Plugin 
Menu (Ctrl-F4) or select "Custom" from the Main Menu (F4).  Activate the ImpulsiveBurn Plugin 
which is shown alongside any other active Plugins.  A dialog window will pop up.  Wait until your 
vessel is in the desired burn location (e.g. apogee or perigee) and set the desired attitude.  
Now, enter the desired delta-v in km/sec in the dialog and click the "Burn" button.  It is 
illustrative to watch the Orbit MFD while doing this - in fact this is an excellent way to teach 
hands on Hohmann Transfers right off, with little segway into the reality of non-impulsive burns.  
 
Impulsive Thrust will be applied positively with respect to the +Z (defined as +Thrust by 
convention) axis.  *Note: the next version may do something fancy, like optionally applying 
the impulse along actual thrust vectors of the main engines if they're non-standard, but really 
the idea of ImpulsiveBurn is to simplify things for beginners and students - not complicate.


SOURCE CODE
***********
I'll probably release the source in a future version, but it's really not that complicated.


BUGS AND FEEDBACK
*****************
Please, I welcome feedback.  In particular, did you find this addon useful in educating students?


AKNOWLEDGEMENTS
***************
Thanks go to Chris Knestrick.  I hijacked his ReadMe format and some content to streamline the 
writing of this ReadMe.  But it was done in an effort to conform to Orbiter standards.  Please 
forgive!


COPYRIGHT
*********
Copyright 2006 Dan CaJacob

Feel free to distribute this add-on as long as no money is charged and this readme is
included.  This software is free, and consequently provided AS IS; there is no warranty 
of any kind, and the user is responsible for whatever horrible things may happen,
including, but not limited to hair loss, insmonia, or fatigue.  Side effects are
generally mild and include nasuea, headache, dry mouth, and sexual dysfunction.  Consult
your doctor if side effects continue or become bothersome.

Thanks and Enjoy!

Dan


FILES
*****

{Orbiter Directory}/Modules/Plugin/ImpulsiveBurn.dll
{Orbiter Directory}/Doc/ImpulsiveBurn ReadMe.txt