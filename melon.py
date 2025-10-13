import requests
from bs4 import BeautifulSoup

def get_song_nums(song_num_text):
    # 숫자찾기 방법1
    # song_num = []
    # for num in song_num_text:
    #     # 숫자 판별
    #     if num.isdigit():
    #         song_num.append(num)
    # song_num = "".join(song_num)
    song_num = "".join([num for num in song_num_text if num.isdigit()])
    return song_num


headers = {'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win644; x64)AppleWebKit/537.36 (KHTML, like Gecko) Chrome/73.0.3683.86 Safari/537.36'}
data = requests.get('https://www.melon.com/chart/index.htm',headers=headers)

soup = BeautifulSoup(data.text, 'html.parser')

#top_100 = soup.select('#lst50 > td > div')

# 방법1
# lst50 = soup.select(".lst50")
# lst100 = soup.select(".lst100")
#
# lst = lst50 + lst100

# 방법2
#lst = soup.select(".lst50, .lst100")

# 방법3
lst = soup.find_all(class_=["lst50","lst100"])

for rank, i in enumerate(lst, 1):
    title = i.select_one(".ellipsis.rank01 a")
    singer = i.select_one(".ellipsis.rank02 > a")
    singer_link = get_song_nums(singer['href'])
    album = i.select_one(".ellipsis.rank03 > a")
    album_link = get_song_nums(album['href'])
    print(f"{rank} : {title.text}")
    print(f"{singer.text} : https://www.melon.com/artist/timeline.htm?artistId={singer_link}")
    print(f"{album.text} : https://www.melon.com/album/detail.htm?albumId={album_link}")
    print()