Use python 3.11.13
and install the required libraries from requirements.txt file
use torch==2.6.0 version

/////////////////////////////////////////////////////////////////////////////////////////////////////////////////


What Is the Dataset?

Link: https://www.kaggle.com/competitions/human-protein-atlas-image-classification/data

Data Source: Provided by the Human Protein Atlas project, aiming to map subcellular protein localization in human cells using fluorescence microscopy 

Images: Each sample is a collage of four grayscale microscopy channels—green (protein of interest), blue (nucleus), red (microtubules), and yellow (endoplasmic reticulum)—combined into a single 4-channel image (512×512 PNG)

Labels: There are 28 possible classes (various organelles/substructures) and each image can belong to multiple labels (multi-label classification). There are approx. 31,000 training samples and 11,000 test sample

Here is the class distribution:
Class 0: 12885 samples
Class 1: 1254 samples
Class 2: 3621 samples
Class 3: 1561 samples
Class 4: 1858 samples
Class 5: 2513 samples
Class 6: 1008 samples
Class 7: 2822 samples
Class 8: 53 samples
Class 9: 45 samples
Class 10: 28 samples
Class 11: 1093 samples
Class 12: 688 samples
Class 13: 537 samples
Class 14: 1066 samples
Class 15: 21 samples
Class 16: 530 samples
Class 17: 210 samples
Class 18: 902 samples
Class 19: 1482 samples
Class 20: 172 samples
Class 21: 3777 samples
Class 22: 802 samples
Class 23: 2965 samples
Class 24: 322 samples
Class 25: 8228 samples
Class 26: 328 samples
Class 27: 11 samples

Why missclassification is happening:

Severe class imbalance – Rare classes (e.g., Class 27 with only 11 samples) are underrepresented and often ignored during training.

Visual similarity between classes – Some proteins look similar in fluorescence images, causing confusion (e.g., nucleus vs. nucleoli).

Multi-label complexity – Multiple labels per image make it harder to learn clear class boundaries.

Noisy or low-quality images – Blurry, low-intensity, or artifact-heavy images can confuse the model.


The Human Protein Atlas (HPA) dataset on Kaggle contains thousands of high-resolution fluorescence microscopy images of human cells. The data is designed for a multi-label image classification challenge, requiring models to identify the specific subcellular location(s) of proteins within individual cells. 

Core components of the dataset
Multi-channel images: Each training sample consists of four different image files, or channels, that represent key cellular components.

Green: The protein of interest, stained with an antibody. The task is to classify this channel's staining pattern.
Blue: The cell nucleus, used as a reference marker.
Red: Microtubules, part of the cytoskeleton, also a reference marker.
Yellow: The endoplasmic reticulum (ER), another reference marker.


Weakly supervised labels: The training data provides "weak" image-level labels, meaning a label applies to the entire image rather than a single cell. An image might contain multiple cells, each with a different protein localization, so the image-level label is an aggregate of all patterns present.


Multi-label classification: The task is a multi-label problem because a protein can be located in multiple compartments of the cell at the same time. For example, an image might have labels for both the nucleoplasm and the nuclear membrane.


Label categories: The dataset classifies proteins into up to 28 different categories based on their subcellular location, including various organelles and cellular structures.

Cell types: Images were captured from many different cell lines, which adds complexity to the task because the morphology and appearance of proteins can vary significantly across cell types. 
Common challenges for models using this dataset
Weak labels: Models must learn to accurately classify individual cells when only image-level labels are available for training. Competitors must segment individual cells and then predict labels for each segmented cell.

Class imbalance: There is a large imbalance in the frequency of different labels within the dataset. Some labels, like "nucleoplasm," are very common, while rare classes, such as "rods and rings," have very few training examples.

Segmentation: The competition requires both the segmentation of individual cells within an image and the classification of the protein localization pattern in each segmented cell.

/////////////////////////////////////////////////////////////////////////////////////////////////////////////////










