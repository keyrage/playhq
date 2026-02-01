#!/playhq/bin/python
import curl_cffi
import json
import pandas as pd
import sys
import pyarrow
import getopt
import os
#import termplotlib as tpl
#import numpy as np

#Constants
ORGANISATION_ID = "2ddf646d"

def print_analysis(title,results):
    print(" ")
    print(title + ": ") #This gets the row with the lowest value
    for result in results:
        print("     " + result[0] + " - " + result [1])

def get_fixtures(url,headers,impersonation,roundid):
    ourfixtures= {"operationName":"discoverFixtureByRound","variables":{"roundID":roundid},"query":"query discoverFixtureByRound($roundID: ID!) {\n  discoverFixtureByRound(roundID: $roundID) {\n    ...RoundFixtureFragment\n    __typename\n  }\n}\n\nfragment RoundFixtureFragment on DiscoverRoundFixture {\n  byes {\n    ...RoundFixtureDiscoverTeamFragment\n    __typename\n  }\n  games {\n    id\n    alias\n    pool {\n      id\n      name\n      __typename\n    }\n    away {\n      ...RoundFixtureTeamFragment\n      __typename\n    }\n    home {\n      ...RoundFixtureTeamFragment\n      __typename\n    }\n    result {\n      winner {\n        name\n        value\n        __typename\n      }\n      outcome {\n        name\n        value\n        __typename\n      }\n      home {\n        outcome {\n          name\n          value\n          __typename\n        }\n        statistics {\n          count\n          type {\n            value\n            __typename\n          }\n          __typename\n        }\n        periods {\n          period {\n            label\n            value\n            __typename\n          }\n          type\n          closureStatus\n          statistics {\n            count\n            type {\n              label\n              value\n              __typename\n            }\n            __typename\n          }\n          __typename\n        }\n        gameOutcomeDescription\n        __typename\n      }\n      away {\n        outcome {\n          name\n          value\n          __typename\n        }\n        statistics {\n          count\n          type {\n            value\n            __typename\n          }\n          __typename\n        }\n        periods {\n          period {\n            label\n            value\n            __typename\n          }\n          type\n          closureStatus\n          statistics {\n            count\n            type {\n              label\n              value\n              __typename\n            }\n            __typename\n          }\n          __typename\n        }\n        __typename\n      }\n      __typename\n    }\n    status {\n      name\n      value\n      __typename\n    }\n    date\n    dates\n    allocation {\n      time\n      dateTimeList {\n        date\n        time\n        __typename\n      }\n      court {\n        id\n        name\n        abbreviatedName\n        latitude\n        longitude\n        venue {\n          id\n          name\n          abbreviatedName\n          latitude\n          longitude\n          address\n          suburb\n          state\n          postcode\n          country\n          __typename\n        }\n        __typename\n      }\n      __typename\n    }\n    isStale\n    gameType {\n      name\n      value\n      eScoringSettings {\n        dismissalsPerBatter\n        legalBallsPerOver\n        __typename\n      }\n      __typename\n    }\n    __typename\n  }\n  __typename\n}\n\nfragment RoundFixtureDiscoverTeamFragment on DiscoverTeam {\n  id\n  name\n  logo {\n    sizes {\n      url\n      dimensions {\n        width\n        height\n        __typename\n      }\n      __typename\n    }\n    __typename\n  }\n  season {\n    id\n    name\n    competition {\n      id\n      name\n      __typename\n    }\n    __typename\n  }\n  organisation {\n    id\n    name\n    type\n    __typename\n  }\n  __typename\n}\n\nfragment RoundFixtureTeamFragment on DiscoverPossibleTeam {\n  ... on ProvisionalTeam {\n    name\n    pool {\n      id\n      name\n      __typename\n    }\n    __typename\n  }\n  ...RoundFixtureDiscoverTeamFragment\n  __typename\n}\n"}
    r = curl_cffi.post(url=url,impersonate=impersonation,headers=headers,json=ourfixtures)
    result = []
    for game in r.json()['data']['discoverFixtureByRound']['games']:
        result.append(game['id'])
    return result

def get_seasons(url,headers,impersonation,season_filter=None):
    ourseasons={"operationName":"discoverCompetitions","variables":{"organisationID":ORGANISATION_ID,"organisationCode":ORGANISATION_ID},"query":"query discoverCompetitions($organisationID: ID!, $organisationCode: String!) {\n  discoverCompetitions(organisationID: $organisationID) {\n    id\n    name\n    seasons(organisationID: $organisationID) {\n      id\n      name\n      startDate\n      endDate\n      status {\n        name\n        value\n        __typename\n      }\n      __typename\n    }\n    organisation {\n      id\n      name\n      logo {\n        sizes {\n          url\n          dimensions {\n            width\n            height\n            __typename\n          }\n          __typename\n        }\n        __typename\n      }\n      __typename\n    }\n    __typename\n  }\n  discoverOrganisation(code: $organisationCode) {\n    ...OrganisationDetails\n    __typename\n  }\n  tenantConfiguration {\n    label\n    sport {\n      name\n      __typename\n    }\n    ...TenantContactRolesConfiguration\n    __typename\n  }\n}\n\nfragment OrganisationDetails on DiscoverOrganisation {\n  id\n  type\n  name\n  email\n  contactNumber\n  websiteUrl\n  address {\n    id\n    line1\n    suburb\n    postcode\n    state\n    country\n    __typename\n  }\n  logo {\n    sizes {\n      url\n      dimensions {\n        width\n        height\n        __typename\n      }\n      __typename\n    }\n    __typename\n  }\n  contacts {\n    id\n    firstName\n    lastName\n    position\n    email\n    phone\n    __typename\n  }\n  shopVisible\n  __typename\n}\n\nfragment TenantContactRolesConfiguration on TenantConfiguration {\n  contactRoles {\n    name\n    value\n    __typename\n  }\n  __typename\n}\n"}
    r = curl_cffi.post(url=url,impersonate=impersonation,headers=headers,json=ourseasons)
    output = r.json()
    result=[]
    for competitions in output['data']['discoverCompetitions']:
        print ("Competition: " + competitions['name'])
        for seasons in competitions['seasons']:
            if seasons['status']['value'] != 'UPCOMING':
                # Apply season name filter if provided
                if season_filter is None or season_filter.lower() in seasons['name'].lower():
                    print("   Season: " + seasons['name'] + " - " + seasons['status']['name'])
                    result.append(seasons['id'])
    return result

def get_grades(url,headers,impersonation,seasonid,grade_filter=None):
    ourgrades={"operationName":"gradeListDiscoverSeason","variables":{"id":"fa4b9fc7"},"query":"query gradeListDiscoverSeason($id: String!) {\n  discoverSeason(seasonID: $id) {\n    id\n    name\n    competition {\n      id\n      name\n      type\n      organisation {\n        ...OrganisationDetails\n        __typename\n      }\n      __typename\n    }\n    status {\n      name\n      value\n      __typename\n    }\n    grades {\n      id\n      name\n      day {\n        name\n        value\n        __typename\n      }\n      gender {\n        name\n        value\n        __typename\n      }\n      age {\n        name\n        value\n        __typename\n      }\n      __typename\n    }\n    __typename\n  }\n  tenantConfiguration {\n    label\n    competition {\n      ageGroups {\n        name\n        value\n        __typename\n      }\n      genders {\n        name\n        value\n        __typename\n      }\n      __typename\n    }\n    ...TenantContactRolesConfiguration\n    __typename\n  }\n}\n\nfragment OrganisationDetails on DiscoverOrganisation {\n  id\n  type\n  name\n  email\n  contactNumber\n  websiteUrl\n  address {\n    id\n    line1\n    suburb\n    postcode\n    state\n    country\n    __typename\n  }\n  logo {\n    sizes {\n      url\n      dimensions {\n        width\n        height\n        __typename\n      }\n      __typename\n    }\n    __typename\n  }\n  contacts {\n    id\n    firstName\n    lastName\n    position\n    email\n    phone\n    __typename\n  }\n  shopVisible\n  __typename\n}\n\nfragment TenantContactRolesConfiguration on TenantConfiguration {\n  contactRoles {\n    name\n    value\n    __typename\n  }\n  __typename\n}\n"}
    r = curl_cffi.post(url=url,impersonate=impersonation,headers=headers,json=ourgrades)
    output = r.json()
    result=[]
    competition_name = output['data']['discoverSeason']['competition']['name']
    season_name = output['data']['discoverSeason']['name']
    for grade in output['data']['discoverSeason']['grades']:
        # Apply grade name filter if provided
        if grade_filter is None or grade_filter.lower() in grade['name'].lower():
            print("   Grade: " + grade['name'])
            result.append({
                'id': grade['id'],
                'name': grade['name'],
                'competition': competition_name,
                'season': season_name
            })
    return result

def get_rounds(url,headers,impersonation,gradeid):
    ourrounds={"operationName":"gradeRounds","variables":{"gradeID":gradeid},"query":"query gradeRounds($gradeID: ID!) {\n  discoverGrade(gradeID: $gradeID) {\n    id\n    name\n    type\n    hideScores\n    dates\n    rounds {\n      id\n      name\n      abbreviatedName\n      current\n      number\n      isFinalsRound\n      provisionalDates\n      __typename\n    }\n    season {\n      id\n      competition {\n        id\n        organisation {\n          id\n          name\n          __typename\n        }\n        __typename\n      }\n      __typename\n    }\n    __typename\n  }\n  tenantConfiguration {\n    label\n    gradeTypes {\n      value\n      isAllPlay\n      features {\n        hasRounds\n        hasSeasonStats\n        hasCareerStats\n        hasGameStats\n        hasFixture\n        hasLadder\n        __typename\n      }\n      __typename\n    }\n    __typename\n  }\n}\n"}
    r = curl_cffi.post(url=url,impersonate=impersonation,headers=headers,json=ourrounds)
    output = r.json()
    result=[]
    for round in output['data']['discoverGrade']['rounds']:
        print("      Round: " + round['name'])
        result.append(round['id'])
    return result

def get_team(url,headers,impersonation,seasonid):
    # 2024 - 10812031
    # 2025 - fa4b9fc7
    ourteams={"operationName":"discoverOrganisationTeams","variables":{"seasonCode":seasonid,"seasonId":seasonid,"organisationCode":ORGANISATION_ID,"organisationId":ORGANISATION_ID},"query":"query discoverOrganisationTeams($seasonCode: String!, $seasonId: ID!, $organisationCode: String!, $organisationId: ID!) {  discoverSeason(seasonID: $seasonCode) {    id    name    competition {      id      name      organisation {        id        name        logo {          sizes {            url            dimensions {              width              height              __typename            }            __typename          }          __typename        }        __typename      }      __typename    }    status {      name      value      __typename    }    grades {      id      name      __typename    }    __typename  }  tenantConfiguration {    label    competition {      ageGroups {        name        value        __typename      }      genders {        name        value        __typename      }      __typename    }    ...TenantContactRolesConfiguration    __typename  }  discoverTeams(filter: {seasonID: $seasonId, organisationID: $organisationId}) {    id    name    gender {      name      value      __typename    }    ageGroup {      name      value      __typename    }    grade {      id      name      __typename    }    __typename  }  discoverOrganisation(code: $organisationCode) {    ...OrganisationDetails    __typename  }}fragment OrganisationDetails on DiscoverOrganisation {  id  type  name  email  contactNumber  websiteUrl  address {    id    line1    suburb    postcode    state    country    __typename  }  logo {    sizes {      url      dimensions {        width        height        __typename      }      __typename    }    __typename  }  contacts {    id    firstName    lastName    position    email    phone    __typename  }  shopVisible  __typename}fragment TenantContactRolesConfiguration on TenantConfiguration {  contactRoles {    name    value    __typename  }  __typename}"}
    r = curl_cffi.post(url=url,impersonate=impersonation,headers=headers,json=ourteams)
    output = r.json()
    result=[]
    for team in output['data']['discoverTeams']:
        #if teamname in team['name']:
        result.append(team['id'])
        
    return result

def get_game(url,headers,impersonation,fixture):
    ourgames = {"operationName":"gameView","variables":{"gameId":fixture,"gameStatisticsFilter":{"classification":"TOTAL"}},"query":"query gameView($gameId: ID!, $gameStatisticsFilter: GameStatisticsFilter!) {  discoverGame(gameID: $gameId) {    id    alias    away {      ...TeamFragment          }    home {      ...TeamFragment          }    result {      winner {        name        value              }      outcome {        name        value              }      home {        score        outcome {          name          value                  }        statistics {          count          type {            value                      }                  }        periods {          period {            label            value                      }          type          closureStatus          statistics {            count            type {              label              value                          }                      }                  }        gameOutcomeDescription        revisedTarget {          runs          overLimit                  }              }      away {        score        outcome {          name          value                  }        statistics {          count          type {            value                      }                  }        periods {          period {            label            value                      }          type          closureStatus          statistics {            count            type {              label              value                          }                      }                  }        revisedTarget {          runs          overLimit                  }              }          }    status {      name      value          }    round {      id      name      abbreviatedName      grade {        id        name        day {          name          value                  }        hideScores        season {          id          name          competition {            id            name            organisation {              ...OrganisationDetails                          }                      }                  }        gameEvents {          participantEvents {            type            label            shortName            value            pointValue            applicableTo            advanced                      }          periodEvents {            value                      }                  }        hasPeriodScores        periodScoresDisplayType {          name          value                  }        periods {          shortName          value                  }        playerPoints {          enforceTeamTotalCap          teamPlayerPointsCap          publicVisible                  }        bestPlayers {          max                  }        gameStatisticsConfiguration {          gameStatistics(filter: $gameStatisticsFilter) {            type            glossary {              default {                name                shortName                message                labelName                              }              scoring {                name                shortName                message                labelName                              }                          }            value            pointValue            applicableTo            required            max                      }                  }        lineupRemainsWhenGameStarted              }          }    date    dates    allocation {      time      dateTimeList {        date        time              }      court {        id        abbreviatedName        name        venue {          id          name          latitude          longitude          address          suburb          state          postcode                  }              }          }    statistics {      home {        ...GameViewGameTeamStatisticsFragment              }      away {        ...GameViewGameTeamStatisticsFragment              }      shared {        period {          label          shortName          value                  }        type        status        statistics {          count          type {            value                      }                  }        side        players {          playerID          teamID          role                  }        dismissalType        displayOrder              }          }       }  }fragment TeamFragment on DiscoverPossibleTeam {  ... on ProvisionalTeam {    name    pool {      id      name          }      }  ...DiscoverTeamFragment  }fragment DiscoverTeamFragment on DiscoverTeam {  id  name  season {    id    name    competition {      id      name          }      }  organisation {    id    name    type      }  playerPointsCap  }fragment OrganisationDetails on DiscoverOrganisation {  id  type  name  email  contactNumber  websiteUrl  address {    id    line1    suburb    postcode    state    country      }  shopVisible  }fragment GameViewGameTeamStatisticsFragment on DiscoverGameTeamStatistics {  players {    playerNumber    player {      ... on DiscoverParticipant {        id        profile {          id          firstName          lastName                  }        hasSeasonPermit              }      ... on DiscoverParticipantFillInPlayer {        id        profile {          id          firstName          lastName                  }        hasSeasonPermit              }      ... on DiscoverGamePermitFillInPlayer {        id        profile {          id          firstName          lastName                  }              }      ... on DiscoverRegularFillInPlayer {        id        name              }      ... on DiscoverAnonymousParticipant {        id        name        hasGamePermit        hasSeasonPermit              }          }    periodStatistics {      period {        label        shortName        value              }      type      statistics {       count        details {          value                  }              }      status      side      displayOrder          }    periods {      period {        label        shortName        value              }      overtimeSequenceNo      inGamePositions {        shortName              }          }    playerPoints    playerPosition {      positionType      shortName      order          }    captain {      name      shortName          }    lineupOrder      }  statistics {    count    type {      value      pointValue          }      }      }"}
    output = (curl_cffi.post(url=url,impersonate=impersonation,headers=headers,json=ourgames)).json()
    return output

def get_gamestats(game):
    if game['data']['discoverGame']['result'] is None:
        print ("No Result")
        stats = None
    elif game['data']['discoverGame']['result']['outcome']['name'] == "Forfeit":
        print ("HERE -> " + game['data']['discoverGame']['result']['outcome']['name'])
        stats = None
    else:
            stats = [
                {
                'team': game['data']['discoverGame']['home']['name'],
                'statistics': game['data']['discoverGame']['statistics']['home'],
                'round': game['data']['discoverGame']['round'],
                'result': game['data']['discoverGame']['result']['home']
            },
            {   
                'team': game['data']['discoverGame']['away']['name'],
                'statistics': game['data']['discoverGame']['statistics']['away'],
                'round': game['data']['discoverGame']['round'],
                'result': game['data']['discoverGame']['result']['away']
            }
            ]
        
    return stats

def save_stats(df,path):
    df.to_parquet(path=path)
    
def create_bowlingstats(data,teamfilter=None):
    bowlingStats = data.groupby(['name','team']).agg(
        runs_incurred = ('RUNS','sum'),
        wides_bowled = ('WIDES','sum'),
        overs_bowled = ('OVERS','sum'),
        wickets_taken = ('WICKETS','sum'),
        no_balls_bowled = ('NO_BALLS','sum'),
        maidens = ('MAIDENS','sum'),
        games = ('round','count')
    )
    
    bowlingStats['economy'] = bowlingStats['runs_incurred'] / bowlingStats['overs_bowled']
    bowlingStats['extras'] = bowlingStats['wides_bowled'] + bowlingStats['no_balls_bowled']
    bowlingStats['extras_per_over'] = bowlingStats['extras'] / bowlingStats['overs_bowled']
    bowlingStats['runs_less_extras_per_over'] = (bowlingStats['runs_incurred'] - bowlingStats['extras']) / bowlingStats['overs_bowled']
    bowlingStats['overs_per_wicket'] = bowlingStats['overs_bowled'] / bowlingStats['wickets_taken']
    bowlingStats['runs_less_wickets_per_over'] = (bowlingStats['runs_incurred'] - (bowlingStats['wickets_taken'] * 3)) / bowlingStats['overs_bowled']

    # Filter by team if teamfilter is provided
    if teamfilter:
        bowlingStats = bowlingStats[bowlingStats.index.get_level_values('team').str.lower().str.contains(teamfilter.lower())]

    return bowlingStats

def create_battingstats(data,teamfilter=None):
    battingStats = data.groupby(['name','team']).agg(
        runs = ('TOTAL_RUNS','sum'),
        fours = ('FOURS','sum'),
        sixes = ('SIXES','sum'),
        balls_faced = ('BALLS_FACED','sum'),
        strike_rate = ('STRIKE_RATE','mean'),
        games = ('round','count')
    )
    battingStats['runs_per_ball'] = battingStats['runs'] / battingStats['balls_faced']
    battingStats['fours_per_game'] = battingStats['fours'] / battingStats['games']

    # Filter by team if teamfilter is provided
    if teamfilter:
        battingStats = battingStats[battingStats.index.get_level_values('team').str.lower().str.contains(teamfilter.lower())]

    return battingStats

def create_fieldingstats(data,teamfilter=None):
    fieldingStats = data.groupby(['name','team']).agg(
        catches = ('TOTAL_CATCHES','sum'),
        run_outs = ('TOTAL_RUN_OUTS','sum'),
        games = ('round','count')
    )

    # Filter by team if teamfilter is provided
    if teamfilter:
        fieldingStats = fieldingStats[fieldingStats.index.get_level_values('team').str.lower().str.contains(teamfilter.lower())]

    return fieldingStats

def create_teamstats(data):
    teamStats = data.groupby(['round','gameOutcomeDiscription']).agg(
        runs = ('TOTAL_RUNS','sum'),
        no_balls_bowled = ('NO_BALLS','sum'),
        wides_bowled = ('WIDES','sum'),
        wickets_taken = ('WICKETS','sum'),
        players = ('name','count')
    )
    teamStats['extras_incurred'] = teamStats['wides_bowled'] + teamStats['no_balls_bowled']
    teamStats['extras_incurred_per_player'] = teamStats['extras_incurred'] / teamStats['players']

    return teamStats

def main(args=None):
    action = sys.argv[1] # The action the operator wants to perform: "get-stats" - get the stats from playhq and save the to a file "load-stats" - load the stats from a saved file(s)
    args = sys.argv[2:]
    options = "p:a:t:s:g:P:n"
    long_options = ["path=","analyse=","filter-team=","season=","grade=","player=","narrative"]
    path = None
    analysisType = None
    teamFilter = None
    narrative = False
    arguments, argvalues = getopt.getopt(args,options,long_options)
    for currentArg,currentArgValue in arguments:
        if currentArg in ("-p","-path"):
            path = currentArgValue
        if currentArg in ("-a","--analyse"):
            analysisType = currentArgValue
        if currentArg in ("-t","--filter-team"):
            teamFilter = currentArgValue
        if currentArg in ("-s","--season"):
            seasonFilter = currentArgValue
        if currentArg in ("-g","--grade"):
            gradeFilter = currentArgValue
        if currentArg in ("-P","--player"):
            playerFilter = currentArgValue
        if currentArg in ("-n","--narrative"):
            narrative = True
    if path is None:
        path = "./stats"

    if analysisType is None:
        analysisType = "all"

    if action == 'get-stats':
        #ourTeam = '745da7d4'#'b2795a71'#'b1a24ffc' # '745da7d4'
        url = "https://api.playhq.com/graphql"
        headers = {"tenant":"new-zealand-cricket","Origin":"https://www.playhq.com"}
        impersonation = "chrome"
        #teamName = "HPCC U10 Boys Heat" #"HPCC U10 Boys Whirlwinds"
        
        # Ensure directory exists
        if not os.path.exists(path):
            os.makedirs(path)
        
        seasons = get_seasons(url,headers,impersonation,seasonFilter)
        for season in seasons:
            ourGrades = get_grades(url,headers,impersonation,season,gradeFilter)
            if ourGrades is not None:
                for grade in ourGrades:
                    ourstats = []
                    rounds = get_rounds(url,headers,impersonation,grade['id'])
                    for round in rounds:
                        fixtures = get_fixtures(url,headers,impersonation,round)
                        for fixture in fixtures:
                            game = get_game(url,headers,impersonation,fixture)
                            if game['data']['discoverGame']['status']['value'] == 'FINAL':
                                gameStats = get_gamestats(game) # TODO Need to get home and away and note team names
                                print("     Processing Game: " + game['data']['discoverGame']['home']['name'] + " vs " + game['data']['discoverGame']['away']['name'])
                                if gameStats is not None:
                                    count = 0
                                    for stat in gameStats:
                                        print("   Stats for Team: " + stat['team'] )
                                        for player in stat['statistics']['players']:
                                            if 'profile' in player['player']:
                                                #if 'DID_NOT_BAT' not in stat['periodStatistics']['status']:
                                                profile = player['player']['profile']
                                                print(profile['firstName'] + " " + profile['lastName'])
                                                #print(json.dumps(stat['periodStatistics'],indent=2))
                                                data = {
                                                    "name": profile ['firstName'] + " " + profile['lastName'],
                                                    "team" : stat['team'],
                                                    "round": stat['round']['name'],
                                                    "season": stat['round']['grade']['season']['name'],
                                                    "gameOutcomeDiscription":game['data']['discoverGame']['result']['home']['gameOutcomeDescription'],
                                                }
                                                for periodStats in player['periodStatistics']:
                                                
                                                    if 'status' in periodStats:
                                                        if periodStats['status'] == 'DID_NOT_BAT':
                                                            data['NOT_PLAYED'] = 1
                                                    for periodStat in periodStats['statistics']:
                                                        #print("  " + periodStat['details']['value'] + " : " + str(periodStat['count']))
                                                        data[periodStat['details']['value']] = periodStat['count']
                                                        count += 1
                                                ourstats.append(data)
                    
                    # Save stats for this grade
                    if ourstats:
                        df = pd.DataFrame(ourstats).fillna(0)
                        # Create filename: competition-season-grade.pq
                        filename = f"{grade['competition']}-{grade['season']}-{grade['name']}.pq".replace(' ', '_').replace('/', '-')
                        filepath = os.path.join(path, filename)
                        save_stats(df, filepath)
                        print(f"Saved {len(ourstats)} records to {filepath}")
                        ourstats.clear()

    if action == 'load-stats':
        # Read all parquet files from the directory
        if os.path.isdir(path):
            parquet_files = [f for f in os.listdir(path) if f.endswith('.pq')]
            if not parquet_files:
                print(f"No parquet files found in directory: {path}")
                return
            print(f"Loading {len(parquet_files)} parquet file(s) from {path}")
            dataframes = []
            for pq_file in parquet_files:
                filepath = os.path.join(path, pq_file)
                df = pd.read_parquet(filepath)
                dataframes.append(df)
                print(f"  Loaded {pq_file}: {len(df)} records")
            combinedData = pd.concat(dataframes, ignore_index=True).fillna(0)
            print(f"Total records: {len(combinedData)}")
        else:
            # Single file mode for backward compatibility
            combinedData = pd.read_parquet(path)
        
        pd.set_option('display.max_rows', None)
        #####
        # Create the statistics
        bowlingStats = create_bowlingstats(combinedData,teamFilter)
        battingStats = create_battingstats(combinedData,teamFilter)
        fieldingStats = create_fieldingstats(combinedData,teamFilter)
        teamStats = create_teamstats(combinedData)
        
        print(" ")
        if analysisType.lower() == 'raw':
            # Filter by team if teamFilter is provided
            filteredData = combinedData
            if teamFilter:
                filteredData = filteredData[filteredData['team'].str.lower().str.contains(teamFilter.lower())]
            if playerFilter:
                filteredData = filteredData[filteredData['name'].str.lower().str.contains(playerFilter.lower())]
            save_stats(filteredData,"./stats.pq")
            print(filteredData.round(1))
        
        elif analysisType.lower() == 'bowling':
            if narrative:
                wicket_takers = bowlingStats.loc[bowlingStats['overs_per_wicket'] <= 3]
                print_analysis("Likely to take a wicket each game",wicket_takers.index.to_list())
                minimal_extras = bowlingStats.loc[bowlingStats['extras_per_over'] <= 2]
                print_analysis("Minimises extras",minimal_extras.index.to_list())
                gets_hit = bowlingStats.loc[bowlingStats['runs_less_extras_per_over'] >= 4]
                gets_hit_after_extras = gets_hit.loc[gets_hit['extras_per_over'] >= 6]
                print_analysis("Likely to get hit",gets_hit.index.to_list())
                effective_bowing = bowlingStats.loc[bowlingStats['runs_less_wickets_per_over'] <= 6]
                print_analysis("Most effective bowlers",effective_bowing.index.to_list())
            else:
                print(bowlingStats.round(1).sort_values('runs_less_wickets_per_over', ascending=True))
        
        elif analysisType.lower() == 'batting':
            if narrative:
                hits_fours = battingStats.loc[battingStats['fours_per_game'] >= 1]
                print_analysis("Hits fours",hits_fours.index.to_list())
                hits_runs = battingStats.loc[battingStats['strike_rate'] >= 50]
                print_analysis("Regular scoring",hits_runs.index.to_list())
            else:
                print(battingStats.round(1).sort_values('strike_rate', ascending=False))
        
        elif analysisType.lower() == 'fielding':
            if not narrative:
                print (fieldingStats.round(1))
        
        elif analysisType.lower() == 'mvp':
            if not narrative:
                points = pd.DataFrame(columns = ['batting','bowling','fielding','total'])
                points['batting'] = battingStats['runs']
                points['bowling'] = bowlingStats['wickets_taken'] * 10
                points['fielding'] = fieldingStats['catches'] * 5
                points['total'] = points['batting'] + points['bowling'] + points['fielding']
                print(points.sort_values('total', ascending=False))


if __name__ == "__main__":
    main()