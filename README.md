# Photo Organizer

## How to Run
This program is written in Python 3. Run the file photomgr.py to start the program.

## Packages Used
exifread

Pillow

## Supported Files
|Type  | Extensions | Where the date comes from |
|------|------------|---------------------------|
|Photos| jpg, jpeg, heic, png | EXIF/XMP data |
|Videos| mp4, mov, m4v, 3gp, 3g2 | Date stored in the video, or the file name |
|Videos| avi, mkv, webm, mts, m2ts, wmv, mpg, mpeg | File name only |

File names must contain a full date and time, such as ```VID_20230113_211823.mp4```.
If a video's stored date and file name are less than a day apart, the file name is used,
because many phones store the end of the recording instead of the start.
The date that iPhones store is always used as it is.

## Key Features
- Filter out photos by any EXIF key
- Rename photos and videos with custom format
- Move photos and videos into a organized folder structure

## Image Name Format
|Keyword | Explanation         | Example |
|--------|---------------------|---------|
|YYYY    | Full Year           | 2016    |
|MM      | Month with a 0 when applicable|05|
|DD      | Day with a 0 when applicable|14|
|hh      | Hour with a 0 when applicable|07|
|mm      | Minute with a 0 when applicable|48|
|ss      | Second with a 0 when applicable|44|
|uuu     | Milliseconds with zeros in front when applicable|005|

## Folder Structure
You can use all keywords available in the Image Name Format field. The forward slash ``'/'``` signifies a new folder.

Look at this format for example: ```"YYYY/MM/DD"```.

In this case, all photos taken on the same day will be put in the same folder. ```2016/05/16/IMG-0500.JPG```


## Conditions
To filter files out of the Camera Uploads folder, open the window in Options -> Conditions.

![](./Conditions1.png)
Example of usage.

## Rename
Clicking the ```"Rename"``` button will rename all files in the "Images to filter folder."

---
Creator: Bergþór Þrastarson.
